# Models and checksums

| Role | Model | Files (SHA-256) | Runtime |
|---|---|---|---|
| Coding (full corpus, test set) | Qwen 4 35B-A3B, Unsloth `UD-IQ3_S` GGUF | `Qwen4-35B-A3B-UD-IQ3_S-00001-of-00002.gguf` f90fbe8b2910dab37fb5302320f68282c760370834011f3b914f07641f02380b · `Qwen4-35B-A3B-UD-IQ3_S-00002-of-00002.gguf` 419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4 | llama-server (Ollama 0.40.21), `-ngl 99 -c 12288 -np 1 --flash-attn on --cache-type-k/v q8_0 --jinja` |
| Robustness check (development and test set) | Gemma 4 26B-A4B (`gemma4:26b-a4b`) | Ollama model ID 001e5dafc3c7; blobs sha256-a8bdd07a49b895083bb1420bb895ad9ab3e3b8f7d5cc42c7582ca0fa765eede2, sha256-7e78b02d928be76d0db72d23ba011aeae7fcdd9488358fd83741a8fd10b8556d | Ollama 0.40.21 |

All coding runs: temperature 0, seed 42 (re-runs of failed modules: seed 43), reasoning mode off, context 12,288 tokens, JSON schema output, one call per module.

Coding script at freeze: `pipeline/09b_llm_kodierung_v4.py`, SHA-256 1634c5e1444faaaa3258a018bc26dcc6329cf5021262ec6e1e25e1f38973eea7.
