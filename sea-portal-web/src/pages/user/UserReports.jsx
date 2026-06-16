import React,{useState} from "react";
import {analyticsApi} from "../../utils/api";
export default function UserReports(){
  const[loading,setLoading]=useState(false);const[r,setR]=useState(null);
  async function gen(){setLoading(true);try{const{data}=await analyticsApi.post("/api/v1/reports/generate",{site_id:"global",period_days:7});setR(data);}catch{}setLoading(false);}
  return(<div className="p-6 space-y-6"><h1 className="text-2xl font-bold text-white">📋 Rapports automatisés</h1><div className="grid grid-cols-3 gap-4">{[["☀️","Rapport hebdomadaire PR","IEC 61724-1"],["💧","Rapport qualité eau","OMS 2022 / IWA"],["🔥","Rapport ATEX sécurité","IEC 60079"]].map(([ic,n,d])=>(<div key={n} className="bg-white/5 border border-white/10 rounded-xl p-5 hover:border-white/20"><div className="text-3xl mb-3">{ic}</div><div className="font-semibold text-white">{n}</div><div className="text-xs text-white/40 mt-1">{d}</div></div>))}</div><button onClick={gen} disabled={loading} className="px-5 py-3 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl font-medium disabled:opacity-40">{loading?"Génération…":"📊 Générer rapport"}</button>{r&&<div className="bg-green-500/10 border border-green-500/30 rounded-xl p-4"><div className="text-green-400 font-semibold">✅ Rapport prêt — {r.pages} pages</div><div className="text-xs text-white/50 mt-1">ID: {r.report_id}</div></div>}</div>);
}
