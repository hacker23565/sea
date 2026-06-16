import {useEffect} from "react";
import {useAlertStore} from "../store/alertStore";
import {analyticsApi} from "../utils/api";
export function useAlerts(siteId,interval=30000){
  const{setAlerts,alerts,stats}=useAlertStore();
  useEffect(()=>{let ok=true;const fetch=async()=>{try{const{data}=await analyticsApi.get(`/api/v1/monitoring/alerts/${siteId||"global"}`);if(ok)setAlerts(data.alerts||[]);}catch{}};fetch();const t=setInterval(fetch,interval);return()=>{ok=false;clearInterval(t);};},[siteId,interval]);
  return{alerts,stats};
}
