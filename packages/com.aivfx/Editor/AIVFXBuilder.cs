using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace AIVFX.EditorTools
{
    /// <summary>
    /// Turns JSON recipes (Assets/AIVFX/Recipes/*.json) into ParticleSystem prefabs.
    /// Recipes are meant to be written by an AI agent; see Assets/AIVFX/AGENTS.md for the schema.
    /// </summary>
    public static class AIVFXBuilder
    {
        public const string Root = "Assets/AIVFX";
        public const string RecipeDir = Root + "/Recipes";
        public const string TextureDir = Root + "/Textures";            // project textures (override)
        public const string PackageTextureDir = "Packages/com.aivfx/Textures"; // shipped defaults
        public const string GenDir = Root + "/Generated";
        public const string MatDir = GenDir + "/Materials";
        public const string PrefabDir = GenDir + "/Prefabs";
        public const string SceneDir = Root + "/Scenes";
        public const string ScenePath = SceneDir + "/AIVFX_Demo.unity";

        static readonly Dictionary<string, Material> MatCache = new Dictionary<string, Material>();

        // ---------------------------------------------------------------- menu

        [MenuItem("AIVFX/Build All (recipes + demo scene)", priority = 0)]
        public static void BuildAllMenu()
        {
            var built = BuildAllRecipes();
            BuildDemoScene(built, openScene: true);
            Debug.Log($"[AIVFX] Built {built.Count} effects: {string.Join(", ", built.Select(p => p.name))}");
        }

        [MenuItem("AIVFX/Build Recipes Only", priority = 1)]
        public static void BuildRecipesMenu() => BuildAllRecipes();

        /// <summary>Entry point for command line: Unity -batchmode -projectPath . -executeMethod AIVFX.EditorTools.AIVFXBuilder.BuildAllBatch -quit</summary>
        public static void BuildAllBatch()
        {
            var built = BuildAllRecipes();
            BuildDemoScene(built, openScene: false);
            AIVFXFilmstrip.CaptureAll(built);
        }

        // ---------------------------------------------------------------- recipes

        public static List<GameObject> BuildAllRecipes()
        {
            EnsureFolder(GenDir);
            EnsureFolder(MatDir);
            EnsureFolder(PrefabDir);
            MatCache.Clear();

            var result = new List<GameObject>();
            if (!Directory.Exists(RecipeDir)) return result;

            foreach (var file in Directory.GetFiles(RecipeDir, "*.json").OrderBy(f => f))
            {
                try
                {
                    var prefab = BuildRecipe(file.Replace('\\', '/'));
                    if (prefab != null) result.Add(prefab);
                }
                catch (Exception e)
                {
                    Debug.LogError($"[AIVFX] Recipe {Path.GetFileName(file)} failed: {e.Message}\n{e.StackTrace}");
                }
            }
            AssetDatabase.SaveAssets();
            return result;
        }

        public static GameObject BuildRecipe(string path)
        {
            var json = JObject.Parse(File.ReadAllText(path));
            string name = Str(json, "name", Path.GetFileNameWithoutExtension(path));
            bool loop = Bool(json, "loop", false);
            float duration = Float(json, "duration", 1.5f);
            bool prewarm = Bool(json, "prewarm", false);

            var root = new GameObject(name);
            try
            {
                var fx = root.AddComponent<AIVFXEffect>();
                fx.description = Str(json, "description", "");
                fx.isLooping = loop;

                var layers = json["layers"] as JArray;
                if (layers == null || layers.Count == 0) throw new Exception("recipe has no layers");

                int order = 0;
                foreach (JObject layer in layers)
                {
                    var child = new GameObject(Str(layer, "name", "Layer" + order));
                    child.transform.SetParent(root.transform, false);
                    if (layer["position"] is JArray pos) child.transform.localPosition = Vec3(pos);
                    BuildLayer(child, layer, loop, duration, prewarm, order);
                    order++;
                }

                string prefabPath = $"{PrefabDir}/{name}.prefab";
                var prefab = PrefabUtility.SaveAsPrefabAsset(root, prefabPath);
                return prefab;
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(root);
            }
        }

        static void BuildLayer(GameObject go, JObject L, bool effectLoop, float effectDuration, bool effectPrewarm, int order)
        {
            var ps = go.AddComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            var psr = go.GetComponent<ParticleSystemRenderer>();

            // ---- main
            var main = ps.main;
            main.duration = Mathf.Max(0.05f, Float(L, "duration", effectDuration));
            main.loop = Bool(L, "loop", effectLoop);
            // Prewarm: a looping layer starts as if it already ran one full cycle (no empty ramp-up).
            main.prewarm = main.loop && Bool(L, "prewarm", effectPrewarm);
            main.playOnAwake = true;
            main.startDelay = Curve(L["startDelay"], 0f);
            main.startLifetime = Curve(L["lifetime"], 1f);
            main.startSpeed = Curve(L["speed"], 0f);
            main.startSize = Curve(L["size"], 0.5f);
            main.startRotation = CurveScaled(L["rotation"], 0f, Mathf.Deg2Rad);
            main.startColor = ColorGrad(L["color"], Color.white);
            main.gravityModifier = Curve(L["gravity"], 0f);
            main.maxParticles = Int(L, "maxParticles", 50);
            main.simulationSpace = Str(L, "simulationSpace", "world") == "local"
                ? ParticleSystemSimulationSpace.Local
                : ParticleSystemSimulationSpace.World;
            main.scalingMode = ParticleSystemScalingMode.Hierarchy;
            main.stopAction = ParticleSystemStopAction.None;

            // ---- emission
            var em = ps.emission;
            em.enabled = true;
            em.rateOverTime = Curve(L["rate"], 0f);
            em.rateOverDistance = 0f;
            if (L["bursts"] is JArray bursts)
            {
                var list = new List<ParticleSystem.Burst>();
                foreach (JObject b in bursts)
                {
                    var burst = new ParticleSystem.Burst(Float(b, "time", 0f), Curve(b["count"], 10f));
                    burst.cycleCount = Int(b, "cycles", 1);
                    burst.repeatInterval = Mathf.Max(0.01f, Float(b, "interval", 0.1f));
                    list.Add(burst);
                }
                em.SetBursts(list.ToArray());
            }
            else em.SetBursts(new ParticleSystem.Burst[0]);

            // ---- shape
            var shape = ps.shape;
            if (L["shape"] is JObject S)
            {
                string type = Str(S, "type", "sphere");
                shape.enabled = type != "none";
                switch (type)
                {
                    case "sphere": shape.shapeType = ParticleSystemShapeType.Sphere; break;
                    case "hemisphere": shape.shapeType = ParticleSystemShapeType.Hemisphere; break;
                    case "cone": shape.shapeType = ParticleSystemShapeType.Cone; break;
                    case "circle": shape.shapeType = ParticleSystemShapeType.Circle; break;
                    case "box": shape.shapeType = ParticleSystemShapeType.Box; break;
                    case "edge": shape.shapeType = ParticleSystemShapeType.SingleSidedEdge; break;
                    case "donut": shape.shapeType = ParticleSystemShapeType.Donut; break;
                }
                shape.radius = Float(S, "radius", 0.5f);
                shape.radiusThickness = Float(S, "radiusThickness", 1f);
                shape.angle = Float(S, "angle", 25f);
                shape.arc = Float(S, "arc", 360f);
                shape.donutRadius = Float(S, "donutRadius", 0.1f);
                if (S["rotation"] is JArray rot) shape.rotation = Vec3(rot);
                if (S["box"] is JArray box) shape.scale = Vec3(box);
                shape.randomDirectionAmount = Float(S, "randomDirection", 0f);
            }
            else shape.enabled = false;

            // ---- velocity over lifetime (x/y/z must share a curve mode -> always TwoConstants)
            if (L["velocity"] is JObject V)
            {
                var vol = ps.velocityOverLifetime;
                vol.enabled = true;
                vol.space = Str(V, "space", "local") == "world" ? ParticleSystemSimulationSpace.World : ParticleSystemSimulationSpace.Local;
                vol.x = Range(V["x"]);
                vol.y = Range(V["y"]);
                vol.z = Range(V["z"]);
                vol.orbitalX = new ParticleSystem.MinMaxCurve(0f);
                vol.orbitalY = new ParticleSystem.MinMaxCurve(Float(V, "orbitalY", 0f));
                vol.orbitalZ = new ParticleSystem.MinMaxCurve(0f);
                vol.radial = new ParticleSystem.MinMaxCurve(Float(V, "radial", 0f));
            }

            // ---- drag
            float drag = Float(L, "drag", 0f);
            if (drag > 0f)
            {
                var lim = ps.limitVelocityOverLifetime;
                lim.enabled = true;
                lim.limit = new ParticleSystem.MinMaxCurve(1000f);
                lim.dampen = 0f;
                lim.drag = new ParticleSystem.MinMaxCurve(drag);
                lim.multiplyDragByParticleSize = false;
                lim.multiplyDragByParticleVelocity = false;
            }

            // ---- color over lifetime
            if (L["colorOverLifetime"] is JArray col && col.Count > 0)
            {
                var c = ps.colorOverLifetime;
                c.enabled = true;
                c.color = new ParticleSystem.MinMaxGradient(BuildGradient(col));
            }

            // ---- size over lifetime
            if (L["sizeOverLifetime"] is JArray sol && sol.Count > 0)
            {
                var s = ps.sizeOverLifetime;
                s.enabled = true;
                s.size = new ParticleSystem.MinMaxCurve(1f, AnimCurve(sol));
            }

            // ---- rotation over lifetime (deg/s)
            if (L["rotationOverLifetime"] != null)
            {
                var r = ps.rotationOverLifetime;
                r.enabled = true;
                r.z = CurveScaled(L["rotationOverLifetime"], 0f, Mathf.Deg2Rad);
            }

            // ---- noise
            if (L["noise"] is JObject N)
            {
                var n = ps.noise;
                n.enabled = true;
                n.strength = new ParticleSystem.MinMaxCurve(Float(N, "strength", 0.5f));
                n.frequency = Float(N, "frequency", 0.5f);
                n.scrollSpeed = new ParticleSystem.MinMaxCurve(Float(N, "scrollSpeed", 0.3f));
                n.quality = ParticleSystemNoiseQuality.Low; // mobile
                n.damping = true;
            }

            // ---- flipbook
            if (L["flipbook"] is JObject F)
            {
                var t = ps.textureSheetAnimation;
                t.enabled = true;
                t.mode = ParticleSystemAnimationMode.Grid;
                t.numTilesX = Int(F, "tilesX", 1);
                t.numTilesY = Int(F, "tilesY", 1);
                t.animation = ParticleSystemAnimationType.WholeSheet;
                if (Str(F, "mode", "overLifetime") == "randomFrame")
                {
                    t.frameOverTime = new ParticleSystem.MinMaxCurve(0f, 0.999f);
                    t.cycleCount = 1;
                }
                else
                {
                    t.frameOverTime = new ParticleSystem.MinMaxCurve(1f, AnimationCurve.Linear(0f, 0f, 1f, 1f));
                    t.cycleCount = Int(F, "cycles", 1);
                }
            }

            // ---- renderer
            psr.sharedMaterial = GetMaterial(Str(L, "texture", "T_Glow"), Str(L, "blend", "additive"), Float(L, "intensity", 1f));
            psr.sortingOrder = order;
            psr.shadowCastingMode = ShadowCastingMode.Off;
            psr.receiveShadows = false;
            psr.lightProbeUsage = LightProbeUsage.Off;
            psr.reflectionProbeUsage = ReflectionProbeUsage.Off;
            psr.renderMode = ParticleSystemRenderMode.Billboard;
            // Unity clamps particles to 50% of the viewport by default; that clamp depends on the camera's
            // aspect, so big layers (shields, fireballs) looked different in a square strip, a 16:9 clip and a
            // portrait phone. Effects are sized in world units, so lift the clamp.
            psr.maxParticleSize = 3f;
            if (L["render"] is JObject R)
            {
                switch (Str(R, "mode", "billboard"))
                {
                    case "stretched":
                        psr.renderMode = ParticleSystemRenderMode.Stretch;
                        psr.lengthScale = Float(R, "lengthScale", 1f);
                        psr.velocityScale = Float(R, "velocityScale", 0.1f);
                        break;
                    case "horizontal": psr.renderMode = ParticleSystemRenderMode.HorizontalBillboard; break;
                    case "vertical": psr.renderMode = ParticleSystemRenderMode.VerticalBillboard; break;
                }
                psr.sortingOrder = Int(R, "order", order);
            }
        }

        // ---------------------------------------------------------------- materials

        static Material GetMaterial(string texName, string blend, float intensity)
        {
            string key = $"M_{texName}_{blend}_{intensity.ToString("0.##", CultureInfo.InvariantCulture).Replace('.', 'p')}";
            if (MatCache.TryGetValue(key, out var cached) && cached != null) return cached;

            string path = $"{MatDir}/{key}.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            var shader = Shader.Find("AIVFX/Particle");
            if (shader == null) throw new Exception("Shader AIVFX/Particle not found (did it fail to compile?)");
            if (mat == null)
            {
                mat = new Material(shader);
                AssetDatabase.CreateAsset(mat, path);
            }
            mat.shader = shader;
            var tex = FindTexture(texName);
            if (tex == null) Debug.LogWarning($"[AIVFX] Texture {texName} not found in {TextureDir} or {PackageTextureDir}");
            mat.SetTexture("_BaseMap", tex);
            mat.SetFloat("_Intensity", intensity);
            mat.SetColor("_TintColor", Color.white);
            if (blend == "alpha")
            {
                mat.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
                mat.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
            }
            else // additive
            {
                mat.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
                mat.SetFloat("_DstBlend", (float)BlendMode.One);
            }
            mat.renderQueue = (int)RenderQueue.Transparent;
            EditorUtility.SetDirty(mat);
            MatCache[key] = mat;
            return mat;
        }

        /// <summary>Project texture first (Assets/AIVFX/Textures), then the package default.</summary>
        public static Texture2D FindTexture(string texName) =>
            AssetDatabase.LoadAssetAtPath<Texture2D>($"{TextureDir}/{texName}.png")
            ?? AssetDatabase.LoadAssetAtPath<Texture2D>($"{PackageTextureDir}/{texName}.png");

        // ---------------------------------------------------------------- demo scene

        public static void BuildDemoScene(List<GameObject> effects, bool openScene)
        {
            EnsureFolder(SceneDir);
            if (openScene && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            var camGo = new GameObject("Main Camera") { tag = "MainCamera" };
            var cam = camGo.AddComponent<Camera>();
            ConfigureCamera(cam);

            var showcase = new GameObject("AIVFX Showcase").AddComponent<AIVFXShowcase>();
            showcase.effects = effects.ToArray();

            EditorSceneManager.SaveScene(scene, ScenePath);
            // Package build: never touch EditorBuildSettings.scenes, it belongs to the game.
            AssetDatabase.SaveAssets();

            if (!openScene) return;
            EditorSceneManager.OpenScene(ScenePath);
        }

        public static void ConfigureCamera(Camera cam)
        {
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.07f, 0.08f, 0.12f);
            cam.fieldOfView = 40f;
            cam.nearClipPlane = 0.1f;
            cam.farClipPlane = 100f;
            cam.transform.position = new Vector3(0f, 1.6f, -7.5f);
            cam.transform.LookAt(new Vector3(0f, 1.0f, 0f));
        }

        // ---------------------------------------------------------------- json helpers

        static string Str(JObject o, string k, string d) => o[k] != null && o[k].Type == JTokenType.String ? (string)o[k] : d;
        static bool Bool(JObject o, string k, bool d) => o[k] != null && o[k].Type == JTokenType.Boolean ? (bool)o[k] : d;
        static int Int(JObject o, string k, int d) => o[k] != null && (o[k].Type == JTokenType.Integer || o[k].Type == JTokenType.Float) ? (int)(float)o[k] : d;
        static float Float(JObject o, string k, float d) => o[k] != null && (o[k].Type == JTokenType.Integer || o[k].Type == JTokenType.Float) ? (float)o[k] : d;

        static bool IsNum(JToken t) => t != null && (t.Type == JTokenType.Integer || t.Type == JTokenType.Float);

        /// <summary>number -> constant, [a,b] -> random between two constants.</summary>
        static ParticleSystem.MinMaxCurve Curve(JToken t, float d) => CurveScaled(t, d, 1f);

        static ParticleSystem.MinMaxCurve CurveScaled(JToken t, float d, float scale)
        {
            if (IsNum(t)) return new ParticleSystem.MinMaxCurve((float)t * scale);
            if (t is JArray a && a.Count >= 2) return new ParticleSystem.MinMaxCurve((float)a[0] * scale, (float)a[1] * scale);
            if (t is JArray a1 && a1.Count == 1) return new ParticleSystem.MinMaxCurve((float)a1[0] * scale);
            return new ParticleSystem.MinMaxCurve(d * scale);
        }

        /// <summary>Always TwoConstants so velocity x/y/z share the same mode.</summary>
        static ParticleSystem.MinMaxCurve Range(JToken t)
        {
            if (IsNum(t)) return new ParticleSystem.MinMaxCurve((float)t, (float)t);
            if (t is JArray a && a.Count >= 2) return new ParticleSystem.MinMaxCurve((float)a[0], (float)a[1]);
            return new ParticleSystem.MinMaxCurve(0f, 0f);
        }

        static Vector3 Vec3(JArray a) => new Vector3(
            a.Count > 0 ? (float)a[0] : 0f, a.Count > 1 ? (float)a[1] : 0f, a.Count > 2 ? (float)a[2] : 0f);

        static Color Hex(string s, Color d)
        {
            if (string.IsNullOrEmpty(s)) return d;
            if (!s.StartsWith("#")) s = "#" + s;
            return ColorUtility.TryParseHtmlString(s, out var c) ? c : d;
        }

        static ParticleSystem.MinMaxGradient ColorGrad(JToken t, Color d)
        {
            if (t != null && t.Type == JTokenType.String) return new ParticleSystem.MinMaxGradient(Hex((string)t, d));
            if (t is JArray many && many.Count > 2)
            {
                // 3+ colors: pick one of them at random per particle (fixed-mode gradient, RandomColor)
                int n = Mathf.Min(8, many.Count);
                var keys = new GradientColorKey[n];
                for (int i = 0; i < n; i++) keys[i] = new GradientColorKey(Hex((string)many[i], d), (i + 1f) / n);
                var g = new Gradient { mode = GradientMode.Fixed };
                g.SetKeys(keys, new[] { new GradientAlphaKey(1f, 0f) });
                return new ParticleSystem.MinMaxGradient(g) { mode = ParticleSystemGradientMode.RandomColor };
            }
            if (t is JArray a && a.Count >= 2)
                return new ParticleSystem.MinMaxGradient(Hex((string)a[0], d), Hex((string)a[1], d));
            return new ParticleSystem.MinMaxGradient(d);
        }

        static Gradient BuildGradient(JArray stops)
        {
            var ck = new List<GradientColorKey>();
            var ak = new List<GradientAlphaKey>();
            foreach (JObject s in stops)
            {
                float time = Mathf.Clamp01(Float(s, "t", 0f));
                if (s["color"] != null) ck.Add(new GradientColorKey(Hex((string)s["color"], Color.white), time));
                if (s["alpha"] != null) ak.Add(new GradientAlphaKey(Float(s, "alpha", 1f), time));
            }
            if (ck.Count == 0) ck.Add(new GradientColorKey(Color.white, 0f));
            if (ak.Count == 0) ak.Add(new GradientAlphaKey(1f, 0f));
            var g = new Gradient();
            g.SetKeys(ck.Take(8).ToArray(), ak.Take(8).ToArray());
            return g;
        }

        static AnimationCurve AnimCurve(JArray keys)
        {
            var curve = new AnimationCurve();
            foreach (JObject k in keys) curve.AddKey(Mathf.Clamp01(Float(k, "t", 0f)), Float(k, "v", 1f));
            for (int i = 0; i < curve.length; i++) curve.SmoothTangents(i, 0f);
            return curve;
        }

        public static void EnsureFolder(string path)
        {
            if (AssetDatabase.IsValidFolder(path)) return;
            var parent = Path.GetDirectoryName(path).Replace('\\', '/');
            EnsureFolder(parent);
            AssetDatabase.CreateFolder(parent, Path.GetFileName(path));
        }
    }

    /// <summary>Import settings for VFX textures (clamp, alpha is transparency).</summary>
    public class AIVFXTexturePostprocessor : AssetPostprocessor
    {
        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith(AIVFXBuilder.TextureDir) && !assetPath.StartsWith(AIVFXBuilder.PackageTextureDir)) return;
            var ti = (TextureImporter)assetImporter;
            ti.textureType = TextureImporterType.Default;
            ti.alphaSource = TextureImporterAlphaSource.FromInput;
            ti.alphaIsTransparency = true;
            ti.wrapMode = TextureWrapMode.Clamp;
            ti.mipmapEnabled = true;
            ti.sRGBTexture = true;
            ti.maxTextureSize = 1024;
        }
    }
}
