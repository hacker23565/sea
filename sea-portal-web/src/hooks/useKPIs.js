import {useQuery} from "@tanstack/react-query";
import {analyticsApi} from "../utils/api";
export const useGlobalKPIs=()=>useQuery({queryKey:["global-kpis"],queryFn:()=>analyticsApi.get("/api/v1/monitoring/kpi/global").then(r=>r.data),refetchInterval:30000});
export const useSiteKPIs=(siteId)=>useQuery({queryKey:["kpis",siteId],queryFn:()=>analyticsApi.get(`/api/v1/evaluate/performance/${siteId}`).then(r=>r.data),enabled:!!siteId,refetchInterval:60000});
export const usePrediction=(siteId,module)=>useQuery({queryKey:["pred",siteId,module],queryFn:()=>analyticsApi.post("/api/v1/predict/failure",{site_id:siteId,module}).then(r=>r.data),enabled:!!(siteId&&module),staleTime:300000});
