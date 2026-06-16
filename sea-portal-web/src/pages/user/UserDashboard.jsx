import React from "react";
import {useGlobalKPIs} from "../../hooks/useKPIs";
import StatCard from "../../components/common/StatCard";
import PRChart from "../../components/charts/PRChart";
import {fmt} from "../../utils/format";
const DEMO=[...Array(7)].map((_,i)=>({time:`2025-01-${String(i+1).padStart(2,"0")}T12:00:00Z`,pr_local:0.83+Math.random()*0.09}));
export default function UserDashboard(){const{data:k}=useGlobalKPIs();const s=k?.site_stats;
  return(<div className="p-6 space-y-6"><h1 className="text-2xl font-bold text-white">🏠 Mon tableau de bord</h1><div className="grid grid-cols-2 md:grid-cols-4 gap-4"><StatCard title="Sites actifs" value="12" icon="🗺️" color="blue"/><StatCard title="PR moyen" value={fmt.pct(s?.avg_pr||0.868)} icon="📊" color="purple" subtitle="IEC 61724-1"/><StatCard title="Énergie" value="2.4" unit="MWh/j" icon="⚡" color="yellow" trend={3.2}/><StatCard title="Alertes" value={(k?.alerts?.critical||0)+(k?.alerts?.high||0)} icon="🚨" color="red"/></div><PRChart data={DEMO}/></div>);
}
