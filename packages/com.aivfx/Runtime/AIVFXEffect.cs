using UnityEngine;

namespace AIVFX
{
    /// <summary>Root component of a generated effect. Plays/stops every layer (child ParticleSystem).</summary>
    public class AIVFXEffect : MonoBehaviour
    {
        [TextArea] public string description;
        public bool isLooping;
        [Tooltip("Destroy the GameObject after a one-shot effect finishes.")]
        public bool autoDestroy;

        ParticleSystem[] _systems;

        ParticleSystem[] Systems
        {
            get
            {
                if (_systems == null || _systems.Length == 0)
                    _systems = GetComponentsInChildren<ParticleSystem>(true);
                return _systems;
            }
        }

        public void Play()
        {
            foreach (var ps in Systems)
            {
                ps.Clear(false);
                ps.Play(false);
            }
        }

        public void Stop(bool clear = false)
        {
            foreach (var ps in Systems)
                ps.Stop(false, clear ? ParticleSystemStopBehavior.StopEmittingAndClear : ParticleSystemStopBehavior.StopEmitting);
        }

        public bool IsAlive()
        {
            foreach (var ps in Systems)
                if (ps.IsAlive(false)) return true;
            return false;
        }

        void Update()
        {
            if (autoDestroy && !isLooping && !IsAlive())
                Destroy(gameObject);
        }
    }
}
