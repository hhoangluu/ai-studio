using UnityEngine;

namespace AIVFX
{
    /// <summary>Demo scene driver: shows one effect at a time with Prev / Replay / Next buttons.
    /// Uses IMGUI only, so it works with either input backend and needs no TextMeshPro.</summary>
    public class AIVFXShowcase : MonoBehaviour
    {
        public GameObject[] effects;
        [Tooltip("One-shot effects replay automatically after this many seconds.")]
        public float replayInterval = 2.2f;
        public bool autoNext;
        public float autoNextAfter = 6f;

        int _index;
        GameObject _current;
        AIVFXEffect _currentFx;
        float _timer, _shownFor;
        GUIStyle _title, _body, _button;

        void Start() => Show(0);

        void Update()
        {
            _timer += Time.deltaTime;
            _shownFor += Time.deltaTime;
            if (_currentFx != null && !_currentFx.isLooping && _timer >= replayInterval)
            {
                _currentFx.Play();
                _timer = 0f;
            }
            if (autoNext && _shownFor >= autoNextAfter) Show(_index + 1);
        }

        public void Show(int i)
        {
            if (effects == null || effects.Length == 0) return;
            _index = (i % effects.Length + effects.Length) % effects.Length;
            if (_current != null) Destroy(_current);
            _current = Instantiate(effects[_index], transform.position, Quaternion.identity);
            _currentFx = _current.GetComponent<AIVFXEffect>();
            _timer = 0f;
            _shownFor = 0f;
        }

        void OnGUI()
        {
            if (effects == null || effects.Length == 0)
            {
                GUI.Label(new Rect(20, 20, 600, 40), "No effects. Run menu AIVFX > Build All.");
                return;
            }

            float s = Mathf.Max(1f, Screen.height / 720f);
            GUI.matrix = Matrix4x4.Scale(new Vector3(s, s, 1f));
            float w = Screen.width / s, h = Screen.height / s;

            if (_title == null)
            {
                _title = new GUIStyle(GUI.skin.label) { fontSize = 26, fontStyle = FontStyle.Bold };
                _title.normal.textColor = Color.white;
                _body = new GUIStyle(GUI.skin.label) { fontSize = 15, wordWrap = true };
                _body.normal.textColor = new Color(0.85f, 0.88f, 0.95f);
                _button = new GUIStyle(GUI.skin.button) { fontSize = 18 };
            }

            var name = effects[_index] != null ? effects[_index].name : "?";
            GUI.Label(new Rect(24, 18, w - 48, 36), $"{_index + 1}/{effects.Length}  {name}", _title);
            if (_currentFx != null)
                GUI.Label(new Rect(24, 56, Mathf.Min(560, w - 48), 60), _currentFx.description, _body);

            float bw = 120, bh = 44, y = h - bh - 24, cx = w * 0.5f;
            if (GUI.Button(new Rect(cx - bw * 1.5f - 10, y, bw, bh), "◀ Prev", _button)) Show(_index - 1);
            if (GUI.Button(new Rect(cx - bw * 0.5f, y, bw, bh), "Replay", _button)) { _currentFx?.Play(); _timer = 0; }
            if (GUI.Button(new Rect(cx + bw * 0.5f + 10, y, bw, bh), "Next ▶", _button)) Show(_index + 1);
            autoNext = GUI.Toggle(new Rect(w - 150, y + 12, 140, 24), autoNext, " Auto next");
        }
    }
}
