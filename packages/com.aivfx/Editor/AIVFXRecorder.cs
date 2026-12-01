using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace AIVFX.EditorTools
{
    /// <summary>
    /// Renders each effect frame by frame (deterministic, offscreen) into AIVFX_Clips/&lt;name&gt;/f_0000.png at the project root.
    /// Turn the frames into a video with ffmpeg, e.g.:
    ///   ffmpeg -framerate 30 -i AIVFX_Clips/HitImpact/f_%04d.png -pix_fmt yuv420p HitImpact.mp4
    /// Command line (Editor must be closed):
    ///   Unity -batchmode -projectPath . -executeMethod AIVFX.EditorTools.AIVFXRecorder.RecordBatch -quit [-aivfxClips A,B] [-aivfxBuild]
    /// </summary>
    public static class AIVFXRecorder
    {
        public const string OutDir = "AIVFX_Clips";
        public const int Fps = 30;
        const int Width = 960, Height = 540;
        const float OneShotSeconds = 2.0f, LoopSeconds = 3.0f;

        [MenuItem("AIVFX/Record Clips (PNG frames)", priority = 21)]
        public static void RecordMenu()
        {
            RecordAll(LoadPrefabs(null));
            EditorUtility.RevealInFinder(Path.GetFullPath(OutDir));
        }

        public static void RecordBatch()
        {
            var args = Environment.GetCommandLineArgs();
            HashSet<string> only = null;
            int i = Array.IndexOf(args, "-aivfxClips");
            if (i >= 0 && i + 1 < args.Length)
                only = new HashSet<string>(args[i + 1].Split(',').Select(s => s.Trim()).Where(s => s.Length > 0));
            if (args.Contains("-aivfxBuild"))
            {
                var built = AIVFXBuilder.BuildAllRecipes();
                AIVFXBuilder.BuildDemoScene(built, openScene: false);
                AIVFXFilmstrip.CaptureAll(built);
            }
            RecordAll(LoadPrefabs(only));
        }

        static List<GameObject> LoadPrefabs(HashSet<string> only)
        {
            var list = new List<GameObject>();
            foreach (var guid in AssetDatabase.FindAssets("t:Prefab", new[] { AIVFXBuilder.PrefabDir }))
            {
                var p = AssetDatabase.LoadAssetAtPath<GameObject>(AssetDatabase.GUIDToAssetPath(guid));
                if (p != null && (only == null || only.Contains(p.name))) list.Add(p);
            }
            return list;
        }

        public static void RecordAll(List<GameObject> prefabs)
        {
            Directory.CreateDirectory(OutDir);
            var camGo = new GameObject("__AIVFX_RecorderCam") { hideFlags = HideFlags.HideAndDontSave };
            var cam = camGo.AddComponent<Camera>();
            AIVFXBuilder.ConfigureCamera(cam);
            var rt = new RenderTexture(Width, Height, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
            cam.targetTexture = rt;
            cam.enabled = false;
            var frame = new Texture2D(Width, Height, TextureFormat.RGB24, false);

            try
            {
                foreach (var prefab in prefabs)
                {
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

                    bool loop = systems.Any(s => s.main.loop);
                    float seconds = loop ? LoopSeconds : OneShotSeconds;
                    int frames = Mathf.CeilToInt(seconds * Fps);
                    string dir = Path.Combine(OutDir, prefab.name);
                    if (Directory.Exists(dir)) Directory.Delete(dir, true);
                    Directory.CreateDirectory(dir);

                    for (int f = 0; f < frames; f++)
                    {
                        float t = f / (float)Fps;
                        foreach (var ps in systems) ps.Simulate(t, false, true, true);
                        cam.Render();
                        var prev = RenderTexture.active;
                        RenderTexture.active = rt;
                        frame.ReadPixels(new Rect(0, 0, Width, Height), 0, 0);
                        RenderTexture.active = prev;
                        frame.Apply();
                        File.WriteAllBytes(Path.Combine(dir, $"f_{f:0000}.png"), frame.EncodeToPNG());
                    }
                    UnityEngine.Object.DestroyImmediate(inst);
                    Debug.Log($"[AIVFX] Recorded {prefab.name}: {frames} frames @ {Fps}fps -> {Path.GetFullPath(dir)}");
                }
            }
            finally
            {
                cam.targetTexture = null;
                rt.Release();
                UnityEngine.Object.DestroyImmediate(rt);
                UnityEngine.Object.DestroyImmediate(frame);
                UnityEngine.Object.DestroyImmediate(camGo);
            }
        }
    }
}
