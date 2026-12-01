using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace AIVFX.EditorTools
{
    /// <summary>
    /// Renders each effect at fixed times into one horizontal PNG strip (AIVFX_Filmstrips/&lt;name&gt;.png at the project root).
    /// This is the visual feedback loop: an agent builds a recipe, captures the strip, looks at it, then fixes the recipe.
    /// </summary>
    public static class AIVFXFilmstrip
    {
        public const string OutDir = "AIVFX_Filmstrips";
        static readonly float[] Times = { 0.05f, 0.15f, 0.3f, 0.5f, 0.8f, 1.2f, 1.8f };
        const int Cell = 256;

        [MenuItem("AIVFX/Capture Filmstrips", priority = 20)]
        public static void CaptureMenu()
        {
            var prefabs = new List<GameObject>();
            foreach (var guid in AssetDatabase.FindAssets("t:Prefab", new[] { AIVFXBuilder.PrefabDir }))
                prefabs.Add(AssetDatabase.LoadAssetAtPath<GameObject>(AssetDatabase.GUIDToAssetPath(guid)));
            CaptureAll(prefabs);
            EditorUtility.RevealInFinder(Path.GetFullPath(OutDir));
        }

        public static void CaptureAll(List<GameObject> prefabs)
        {
            Directory.CreateDirectory(OutDir);
            var camGo = new GameObject("__AIVFX_FilmstripCam") { hideFlags = HideFlags.HideAndDontSave };
            var cam = camGo.AddComponent<Camera>();
            AIVFXBuilder.ConfigureCamera(cam);
            var rt = new RenderTexture(Cell, Cell, 24, RenderTextureFormat.ARGB32);
            cam.targetTexture = rt;
            cam.enabled = false;

            try
            {
                foreach (var prefab in prefabs)
                {
                    if (prefab == null) continue;
                    var inst = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
                    inst.hideFlags = HideFlags.HideAndDontSave;
                    inst.transform.position = Vector3.zero;
                    var systems = inst.GetComponentsInChildren<ParticleSystem>(true);
                    foreach (var ps in systems)
                    {
                        ps.Stop(false, ParticleSystemStopBehavior.StopEmittingAndClear);
                        ps.useAutoRandomSeed = false;
                        ps.randomSeed = 12345;
                    }

                    var strip = new Texture2D(Cell * Times.Length, Cell, TextureFormat.RGB24, false);
                    for (int i = 0; i < Times.Length; i++)
                    {
                        foreach (var ps in systems)
                        {
                            ps.Simulate(Times[i], false, true, true);
                        }
                        cam.Render();
                        var prev = RenderTexture.active;
                        RenderTexture.active = rt;
                        strip.ReadPixels(new Rect(0, 0, Cell, Cell), Cell * i, 0);
                        RenderTexture.active = prev;
                    }
                    strip.Apply();
                    File.WriteAllBytes(Path.Combine(OutDir, prefab.name + ".png"), strip.EncodeToPNG());
                    Object.DestroyImmediate(strip);
                    Object.DestroyImmediate(inst);
                }
                Debug.Log($"[AIVFX] Filmstrips ({string.Join("s, ", Times)}s) written to {Path.GetFullPath(OutDir)}");
            }
            finally
            {
                cam.targetTexture = null;
                rt.Release();
                Object.DestroyImmediate(rt);
                Object.DestroyImmediate(camGo);
            }
        }
    }
}
