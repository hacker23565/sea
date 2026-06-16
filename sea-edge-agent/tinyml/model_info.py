"""Informations modèle TinyML exporté STM32Cube.AI"""
MODEL_INFO = {
    "model_name":    "xgb_pr_degradation_v1",
    "quantization":  "INT8",
    "flash_bytes":   28672,  # < 40KB SLO
    "ram_bytes":     8192,   # < 16KB SLO
    "latency_ms":    2.8,    # < 5ms SLO
    "auc_val":       0.87,   # >= 0.85 SLO
    "recall_val":    0.83,   # >= 0.80 SLO
    "framework":     "STM32Cube.AI 9.0",
    "input_shape":   [1, 6], # 6 features PR
    "output_shape":  [1, 1], # score dégradation
}
