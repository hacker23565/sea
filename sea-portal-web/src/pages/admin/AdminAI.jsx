import React,{useState,useRef,useEffect} from "react";
import {analyticsApi} from "../../utils/api";
import {useGlobalKPIs} from "../../hooks/useKPIs";
import StatCard from "../../components/common/StatCard";
import {fmt} from "../../utils/format";
const QQ=["Quels sites ont PR < 80%?","Risques ATEX en cours?","Résumé réseau eau aujourd'hui","Prédiction pannes semaine prochaine"];
export default function AdminAI(){
  const[msgs,setMsgs]=useState([{role:"assistant",content:"Bonjour, je suis l'assistant IA SEA. Que souhaitez-vous analyser ?"}]);
  const[input,setInput]=useState("");const[loading,setLoading]=useState(false);const[sid]=useState(()=>`admin_${Date.now()}`);
  const{data:k}=useGlobalKPIs();const endRef=useRef(null);
  useEffect(()=>{endRef.current?.scrollIntoView({behavior:"smooth"});},[msgs]);
  async function send(q=input){if(!q.trim())return;const question=q.trim();setInput("");setLoading(true);setMsgs(m=>[...m,{role:"user",content:question}]);
    try{const{data}=await analyticsApi.post("/api/v1/chat",{question,site_id:"global",session_id:sid});setMsgs(m=>[...m,{role:"assistant",content:data.answer,tokens:data.tokens_used}]);}catch{setMsgs(m=>[...m,{role:"assistant",content:"Erreur IA. Vérifiez ANTHROPIC_API_KEY."}]);}setLoading(false);}
  return(<div className="p-6 flex flex-col" style={{height:"100vh"}}><h1 className="text-2xl font-bold text-white mb-4">🤖 Analytics IA — Claude Sonnet</h1>
  {k&&<div className="grid grid-cols-4 gap-3 mb-4 flex-shrink-0"><StatCard title="Sites actifs" value={k.site_stats?.active_sites} icon="🗺️" color="green"/><StatCard title="PR moyen" value={fmt.pct(k.site_stats?.avg_pr)} icon="📊" color="purple"/><StatCard title="Alertes critiques" value={k.alerts?.critical||0} icon="🚨" color="red"/><StatCard title="Revenus 24h" value={`${k.site_stats?.market_rev||0}€`} icon="💰" color="yellow"/></div>}
  <div className="flex gap-2 flex-wrap mb-4 flex-shrink-0">{QQ.map(q=><button key={q} onClick={()=>send(q)} className="px-3 py-1.5 bg-white/5 hover:bg-indigo-500/20 border border-white/10 rounded-lg text-xs text-white/60 hover:text-white">{q}</button>)}</div>
  <div className="flex-1 bg-white/5 border border-white/10 rounded-xl p-4 overflow-y-auto space-y-4 min-h-0">{msgs.map((m,i)=>(<div key={i} className={`flex gap-3 ${m.role==="user"?"flex-row-reverse":""}`}><div className="text-lg">{m.role==="user"?"👤":"🤖"}</div><div className={`max-w-3xl px-4 py-3 rounded-xl text-sm leading-relaxed ${m.role==="user"?"bg-indigo-500/20 text-white":"bg-white/5 text-white/90"}`}>{m.content}{m.tokens&&<div className="text-xs text-white/30 mt-1">{m.tokens} tokens</div>}</div></div>))}{loading&&<div className="flex gap-3"><div className="text-lg">🤖</div><div className="bg-white/5 px-4 py-3 rounded-xl flex gap-1">{[0,1,2].map(i=><div key={i} className="w-2 h-2 bg-indigo-400 rounded-full animate-bounce" style={{animationDelay:`${i*0.15}s`}}/>)}</div></div>}<div ref={endRef}/></div>
  <div className="flex gap-3 mt-4 flex-shrink-0"><input className="flex-1 px-4 py-3 rounded-xl bg-white/10 border border-white/20 text-white placeholder-white/40 focus:outline-none focus:border-indigo-400 text-sm" placeholder="Posez une question…" value={input} onChange={e=>setInput(e.target.value)} onKeyDown={e=>e.key==="Enter"&&send()}/><button onClick={()=>send()} disabled={loading||!input.trim()} className="px-5 py-3 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl font-medium disabled:opacity-40">Envoyer</button></div></div>);
}
