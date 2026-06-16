import React,{useState,useEffect} from "react";
import DataTable from "../../components/common/DataTable";
import {fmt} from "../../utils/format";
import axios from "axios";
export default function AdminAudit(){
  const[events,setEvents]=useState([]);const[loading,setLoading]=useState(true);
  useEffect(()=>{const a=JSON.parse(localStorage.getItem("sea-auth")||"{}");const t=a?.state?.token;axios.get("http://localhost:8095/api/v1/audit",{headers:{Authorization:`Bearer ${t}`}}).then(r=>setEvents(r.data.events||[])).catch(()=>{}).finally(()=>setLoading(false));},[]);
  const cols=[{key:"event_type",label:"Type",render:v=><code className="text-xs text-purple-300">{v}</code>},{key:"actor",label:"Acteur"},{key:"action",label:"Action"},{key:"outcome",label:"Résultat",render:v=><span className={`text-xs px-2 py-0.5 rounded-full ${v==="success"?"bg-green-500/20 text-green-400":"bg-red-500/20 text-red-400"}`}>{v}</span>},{key:"timestamp",label:"Date",render:v=>fmt.date(v)}];
  return(<div className="p-6 space-y-6"><div className="flex items-center justify-between"><h1 className="text-2xl font-bold text-white">🔐 Journal d'audit — SHA-256</h1><span className="text-xs text-white/40 bg-white/5 px-3 py-1.5 rounded-lg">RGPD Art.30 · ANSIP Togo</span></div><DataTable columns={cols} rows={events} loading={loading} emptyMessage="Journal vide"/></div>);
}
