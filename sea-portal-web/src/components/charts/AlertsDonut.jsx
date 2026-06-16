import React from "react";
import {PieChart,Pie,Cell,Tooltip,ResponsiveContainer} from "recharts";
const COL={CRITICAL:"#ef4444",HIGH:"#f97316",WARNING:"#f59e0b",INFO:"#3b82f6"};const ICO={CRITICAL:"🚨",HIGH:"⚠️",WARNING:"⚡",INFO:"ℹ️"};
export default function AlertsDonut({data={},title="Répartition alertes"}){
  const chart=Object.entries(data).filter(([,v])=>v>0).map(([k,v])=>({name:k,value:v}));
  const total=Object.values(data).reduce((a,b)=>a+b,0);
  return(<div className="bg-white/5 border border-white/10 rounded-xl p-5"><h3 className="text-white font-semibold mb-2">{title}</h3><div className="text-center text-white/40 text-xs mb-3">Total: {total}</div>{chart.length===0?<div className="text-center py-8 text-green-400">✅ Aucune alerte</div>:<ResponsiveContainer width="100%" height={200}><PieChart><Pie data={chart} cx="50%" cy="50%" innerRadius={55} outerRadius={85} dataKey="value" label={({name,value})=>`${ICO[name]} ${value}`}>{chart.map(e=><Cell key={e.name} fill={COL[e.name]}/>)}</Pie><Tooltip contentStyle={{background:"#111827",border:"1px solid rgba(255,255,255,0.15)",borderRadius:8,color:"#fff"}}/></PieChart></ResponsiveContainer>}</div>);
}
