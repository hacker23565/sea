"""SEA Rule Engine — 28 règles sectorielles"""
from __future__ import annotations
from dataclasses import dataclass,field
from enum import Enum

class Operator(str,Enum):
    LT="lt";GT="gt";LTE="lte";GTE="gte";EQ="eq";NEQ="neq"

class Severity(str,Enum):
    CRITICAL="CRITICAL";HIGH="HIGH";WARNING="WARNING";INFO="INFO"

@dataclass
class AlertRule:
    rule_id:str;module:str;field:str;operator:Operator;threshold:float
    severity:Severity;message:str;norm:str;unit:str="";enabled:bool=True;cooldown_s:int=300;metadata:dict=field(default_factory=dict)
    def evaluate(self,value:float)->bool:
        if not self.enabled:return False
        return {Operator.LT:lambda v,t:v<t,Operator.GT:lambda v,t:v>t,Operator.LTE:lambda v,t:v<=t,Operator.GTE:lambda v,t:v>=t,Operator.EQ:lambda v,t:abs(v-t)<1e-9,Operator.NEQ:lambda v,t:abs(v-t)>=1e-9}[self.operator](value,self.threshold)
    def to_dict(self)->dict:
        return{"rule_id":self.rule_id,"module":self.module,"field":self.field,"operator":self.operator.value,"threshold":self.threshold,"severity":self.severity.value,"message":self.message,"norm":self.norm,"unit":self.unit,"enabled":self.enabled}

SEA_RULES:list[AlertRule]=[
    AlertRule("SW_PR_CRITICAL","SolarWatch","pr_local",Operator.LT,0.70,Severity.CRITICAL,"PR {value:.1%} < 70% — défaut majeur","IEC 61724-1","%"),
    AlertRule("SW_PR_WARNING","SolarWatch","pr_local",Operator.LT,0.80,Severity.WARNING,"PR {value:.1%} < 80% — dégradée","IEC 61724-1","%"),
    AlertRule("SW_TEMP_CRITICAL","SolarWatch","temp_cell_c",Operator.GT,85.0,Severity.CRITICAL,"Température {value:.1f}°C > 85°C","IEC 61215","°C"),
    AlertRule("SW_GHI_LOW","SolarWatch","ghi_wm2",Operator.LT,50.0,Severity.INFO,"Irradiance {value:.0f} W/m² < 50","IEC 61724-1","W/m²"),
    AlertRule("CS_INVERTER","CentraleSolaire","pr_local",Operator.LT,0.72,Severity.CRITICAL,"Centrale {value:.1%} — onduleur défaut","IEC 61724-1","%"),
    AlertRule("GW_VOLT_HIGH","GridWatch","voltage_v",Operator.GT,253.0,Severity.CRITICAL,"Tension {value:.1f}V > 253V surtension","EN 50160","V"),
    AlertRule("GW_VOLT_LOW","GridWatch","voltage_v",Operator.LT,207.0,Severity.HIGH,"Tension {value:.1f}V < 207V sous-tension","EN 50160","V"),
    AlertRule("GW_FREQ_HIGH","GridWatch","frequency_hz",Operator.GT,51.0,Severity.HIGH,"Fréquence {value:.2f}Hz > 51Hz","EN 50160","Hz"),
    AlertRule("GW_FREQ_LOW","GridWatch","frequency_hz",Operator.LT,49.0,Severity.HIGH,"Fréquence {value:.2f}Hz < 49Hz","EN 50160","Hz"),
    AlertRule("GW_THD_HIGH","GridWatch","thd_pct",Operator.GT,8.0,Severity.WARNING,"THD {value:.1f}% > 8%","IEC 61000-3-2","%"),
    AlertRule("AQ_CHLORE_LOW","AquaPotable","m_chlore_mgl",Operator.LT,0.20,Severity.CRITICAL,"Chlore {value:.2f} mg/L < 0.20 OMS","OMS 2022","mg/L"),
    AlertRule("AQ_TURBIDITE","AquaPotable","m_turbidite_ntu",Operator.GT,4.00,Severity.CRITICAL,"Turbidité {value:.1f} NTU > 4","OMS 2022","NTU"),
    AlertRule("AQ_PH_HIGH","AquaPotable","m_ph",Operator.GT,8.50,Severity.HIGH,"pH {value:.2f} > 8.5","OMS 2022","pH"),
    AlertRule("AQ_PH_LOW","AquaPotable","m_ph",Operator.LT,6.50,Severity.HIGH,"pH {value:.2f} < 6.5","OMS 2022","pH"),
    AlertRule("AQ_NRW_HIGH","AquaPotable","m_nrw_ratio",Operator.GT,0.35,Severity.WARNING,"NRW {value:.0%} > 35%","IWA 2022","%"),
    AlertRule("GP_CH4_ATEX","GasPipe","m_ch4_ppm",Operator.GT,10.0,Severity.HIGH,"CH4 {value:.1f} ppm > 10 ppm ATEX","IEC 60079","ppm"),
    AlertRule("GP_CH4_CRITICAL","GasPipe","m_ch4_ppm",Operator.GT,1600.0,Severity.CRITICAL,"CH4 {value:.0f} ppm > 25% LEL EXPLOSION","IEC 60079","ppm"),
    AlertRule("GP_DELTA_MASS","GasPipe","m_delta_mass_pct",Operator.GT,0.003,Severity.HIGH,"Déséquilibre {value:.3f}% fuite probable","AGA-9","%"),
    AlertRule("PP_PRESSURE","PetroPipe","m_pression_bar",Operator.GT,80.0,Severity.CRITICAL,"Pression {value:.1f} bar > MOP","ISO 13623","bar"),
    AlertRule("BTS_SOC_LOW","TelecomBTS","m_soc_pct",Operator.LT,20.0,Severity.HIGH,"SOC {value:.1f}% < 20% critique","ITU-T L.1200","%"),
    AlertRule("BTS_SOC_CRITICAL","TelecomBTS","m_soc_pct",Operator.LT,10.0,Severity.CRITICAL,"SOC {value:.1f}% < 10% coupure imminente","ITU-T L.1200","%"),
    AlertRule("BTS_TEMP_BAT","TelecomBTS","m_temp_bat_c",Operator.GT,50.0,Severity.HIGH,"Temp batterie {value:.1f}°C > 50°C","IEC 62133","°C"),
    AlertRule("WW_VIBRATION","WindWatch","m_vibration_g",Operator.GT,5.0,Severity.HIGH,"Vibration {value:.1f}g > 5g paliers défaut","IEC 61400-25","g"),
    AlertRule("WW_TEMP_GEAR","WindWatch","m_temp_gearbox_c",Operator.GT,80.0,Severity.CRITICAL,"Temp boîte vitesses {value:.1f}°C > 80°C","IEC 61400-25","°C"),
    AlertRule("WW_WIND_ALARM","WindWatch","m_wind_ms",Operator.GT,25.0,Severity.HIGH,"Vent {value:.1f} m/s > 25 arrêt sécurité","IEC 61400-1","m/s"),
    AlertRule("HW_DEBIT_LOW","HydroWatch","m_debit_m3s",Operator.LT,0.5,Severity.WARNING,"Débit {value:.2f} m³/s < 0.5","IEC 60041","m³/s"),
    AlertRule("HW_LEVEL_HIGH","HydroWatch","m_niveau_m",Operator.GT,8.0,Severity.CRITICAL,"Niveau {value:.2f}m > 8m débordement","CEI 60193","m"),
    AlertRule("AA_VWC_CRITICAL","AquaAgri","m_vwc_pct",Operator.LT,20.0,Severity.HIGH,"VWC {value:.1f}% < 20% stress hydrique","FAO 56","%"),
]
RULES_BY_MODULE:dict[str,list[AlertRule]]={}
for _r in SEA_RULES:
    RULES_BY_MODULE.setdefault(_r.module,[]).append(_r)
