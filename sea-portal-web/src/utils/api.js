import axios from "axios";
export const iamApi=axios.create({baseURL:"http://localhost:8095",timeout:10000});
export const analyticsApi=axios.create({baseURL:"http://localhost:8000",timeout:30000});
export const rulesApi=axios.create({baseURL:"http://localhost:8083",timeout:10000});
export const marketApi=axios.create({baseURL:"http://localhost:8086",timeout:10000});
export const telemetryApi=axios.create({baseURL:"http://localhost:8082",timeout:10000});
const api=axios.create({baseURL:"http://localhost:8080",timeout:15000});
api.interceptors.request.use(cfg=>{const a=JSON.parse(localStorage.getItem("sea-auth")||"{}");const t=a?.state?.token;if(t)cfg.headers.Authorization=`Bearer ${t}`;return cfg;});
export default api;
