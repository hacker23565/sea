import React from "react";
import {useAlertStore} from "../../store/alertStore";
import AlertBadge from "../../components/common/AlertBadge";
import DataTable from "../../components/common/DataTable";
import {fmt} from "../../utils/format";
export default function UserAlerts(){const{alerts,stats}=useAlertStore();
  const cols=[{key:"severity",label:"Sévérité",render:v=><AlertBadge severity={v} small/>},{key:"site_id",label:"Site"},{key:"module",label:"Module"},{key:"message",label:"Message"},{key:"value",label:"Valeur",render:(v,r)=>`${fmt.num(v,2)} ${r.unit||""}`},{key:"timestamp",label:"Date",render:v=>fmt.date(v)}];
  return(<div className="p-6 space-y-6"><h1 className="text-2xl font-bold text-white">🚨 Mes alertes</h1><div className="grid grid-cols-4 gap-3">{["CRITICAL","HIGH","WARNING","INFO"].map(sv=>(<div key={sv} className="bg-white/5 border border-white/10 rounded-xl p-3 flex items-center justify-between"><AlertBadge severity={sv} small/><span className="text-xl font-bold text-white">{stats[sv]||0}</span></div>))}</div><DataTable columns={cols} rows={alerts} emptyMessage="✅ Aucune alerte"/></div>);
}
