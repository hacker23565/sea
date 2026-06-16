"""
SEA Data Validator — Validation physique des mesures capteurs
Vérifie plages physiques, cohérence inter-capteurs, valeurs aberrantes
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
import math

# Plages physiques acceptables par module (min, max)
PHYSICAL_BOUNDS: dict[str, dict[str, tuple]] = {
    "SolarWatch": {
        "power_w":      (0, 20_000),
        "voltage_v":    (0, 1500),
        "current_a":    (0, 100),
        "ghi_wm2":      (0, 1400),
        "temp_cell_c":  (-20, 110),
        "pr_local":     (0, 1.05),
        "anomaly_score":(0, 1),
    },
    "GridWatch": {
        "voltage_v":     (150, 300),
        "current_a":     (0, 1000),
        "power_w":       (0, 5_000_000),
        "frequency_hz":  (45, 55),
        "power_factor":  (0, 1),
        "thd_pct":       (0, 50),
    },
    "AquaPotable": {
        "m_flow_m3h":     (0, 10_000),
        "m_pression_bar": (0, 20),
        "m_chlore_mgl":   (0, 10),
        "m_turbidite_ntu":(0, 1000),
        "m_ph":           (0, 14),
        "m_nrw_ratio":    (0, 1),
        "m_temperature_c":(0, 50),
    },
    "GasPipe": {
        "m_ch4_ppm":       (0, 1_000_000),
        "m_pression_bar":  (0, 200),
        "m_flow_m3h":      (0, 100_000),
        "m_h2s_ppm":       (0, 1000),
        "m_co_ppm":        (0, 1000),
        "m_temperature_c": (-40, 80),
    },
    "TelecomBTS": {
        "m_v_bat_v":    (10, 16),
        "m_soc_pct":    (0, 100),
        "m_soh_pct":    (0, 100),
        "m_i_bat_a":    (-100, 100),
        "m_temp_bat_c": (-20, 70),
        "m_signal_dbm": (-140, 0),
        "m_load_w":     (0, 5000),
    },
    "WindWatch": {
        "m_wind_ms":         (0, 100),
        "m_power_w":         (0, 5_000_000),
        "m_vibration_g":     (0, 50),
        "m_rpm":             (0, 3000),
        "m_temp_gearbox_c":  (-20, 150),
    },
    "HydroWatch": {
        "m_debit_m3s":    (0, 10_000),
        "m_niveau_m":     (0, 100),
        "m_power_kw":     (0, 500_000),
        "m_rpm":          (0, 3000),
        "m_temp_eau_c":   (0, 50),
    },
    "AquaAgri": {
        "m_vwc_pct":      (0, 65),
        "m_temp_sol_c":   (-10, 60),
        "m_ec_ds_m":      (0, 20),
        "m_ph":           (3, 11),
        "m_debit_m3h":    (0, 1000),
    },
}


@dataclass
class ValidationResult:
    valid:    bool
    errors:   list[str]
    warnings: list[str]
    cleaned:  dict  # valeurs après nettoyage

    @property
    def has_errors(self) -> bool: return bool(self.errors)
    @property
    def has_warnings(self) -> bool: return bool(self.warnings)


class DataValidator:
    """
    Validation physique et cohérence des mesures IoT SEA.
    Opère avant l'envoi vers le Rule Engine et InfluxDB.
    """

    def validate(self, module: str, metrics: dict) -> ValidationResult:
        errors, warnings, cleaned = [], [], {}
        bounds = PHYSICAL_BOUNDS.get(module, {})

        for key, value in metrics.items():
            if not isinstance(value, (int, float)):
                cleaned[key] = value
                continue

            # NaN / Inf
            if math.isnan(value) or math.isinf(value):
                errors.append(f"{key}: valeur invalide ({value})")
                continue

            if key in bounds:
                lo, hi = bounds[key]
                if value < lo:
                    warnings.append(f"{key}={value} sous le minimum physique {lo}")
                    cleaned[key] = lo
                elif value > hi:
                    warnings.append(f"{key}={value} au-dessus du maximum physique {hi}")
                    cleaned[key] = hi
                else:
                    cleaned[key] = value
            else:
                cleaned[key] = value

        # Cohérence inter-champs SolarWatch
        if module == "SolarWatch":
            v = cleaned.get("voltage_v", 0)
            i = cleaned.get("current_a", 0)
            p = cleaned.get("power_w", 0)
            if v > 0 and i > 0 and p > 0:
                expected_p = v * i
                if abs(p - expected_p) / max(expected_p, 1) > 0.15:
                    warnings.append(f"Incohérence P={p:.0f}W vs V×I={expected_p:.0f}W (>15%)")

        # Cohérence GasPipe : LEL
        if module == "GasPipe" and "m_ch4_ppm" in cleaned:
            lel = cleaned["m_ch4_ppm"] / 40_000 * 100
            cleaned["m_lel_pct"] = round(lel, 4)

        return ValidationResult(
            valid=not bool(errors),
            errors=errors,
            warnings=warnings,
            cleaned=cleaned,
        )

    def validate_batch(self, module: str, records: list[dict]) -> list[ValidationResult]:
        return [self.validate(module, r) for r in records]

    def get_bounds(self, module: str) -> dict:
        return PHYSICAL_BOUNDS.get(module, {})
