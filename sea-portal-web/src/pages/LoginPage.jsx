import React,{useState} from "react";
import {useNavigate} from "react-router-dom";
import {useAuthStore} from "../store/authStore";
import {iamApi} from "../utils/api";
export default function LoginPage(){
  const[email,setEmail]=useState("admin@sea-foundation.org");
  const[pw,setPw]=useState("sea_admin_2025!");
  const[mfa,setMfa]=useState("");const[mfaReq,setMfaReq]=useState(false);
  const[err,setErr]=useState("");const[loading,setLoading]=useState(false);
  const{setAuth}=useAuthStore();const nav=useNavigate();
  async function submit(e){e.preventDefault();setErr("");setLoading(true);
    try{const{data}=await iamApi.post("/api/v1/auth/login",{email,password:pw,mfa_code:mfa||undefined});
      if(data.mfa_required){setMfaReq(true);setLoading(false);return;}
      setAuth({token:data.access_token,refreshToken:data.refresh_token,role:data.role,userId:data.user_id,tenantId:data.tenant_id,permissions:data.permissions,email});
      nav(["ADMIN","OPERATOR"].includes(data.role)?"/admin":"/portal");
    }catch(ex){setErr(ex.response?.data?.detail||"Identifiants invalides");setLoading(false);}
  }
  return(<div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-gray-950 via-indigo-950 to-gray-950"><div className="bg-white/10 backdrop-blur border border-white/20 rounded-2xl p-8 w-full max-w-md shadow-2xl"><div className="text-center mb-8"><div className="text-5xl mb-3">⚡</div><h1 className="text-2xl font-bold text-white">Smart Energy Africa</h1><p className="text-white/50 text-sm mt-1">Plateforme IoT · EPL / Africa Ascent Foundation</p></div><form onSubmit={submit} className="space-y-4"><input className="w-full px-4 py-3 rounded-xl bg-white/10 border border-white/30 text-white placeholder-white/50 focus:outline-none focus:border-indigo-400" type="email" placeholder="Email" value={email} onChange={e=>setEmail(e.target.value)} required/><input className="w-full px-4 py-3 rounded-xl bg-white/10 border border-white/30 text-white placeholder-white/50 focus:outline-none focus:border-indigo-400" type="password" placeholder="Mot de passe" value={pw} onChange={e=>setPw(e.target.value)} required/>{mfaReq&&<input className="w-full px-4 py-3 rounded-xl bg-white/10 border border-yellow-400/50 text-white text-center text-xl tracking-widest focus:outline-none" type="text" placeholder="Code MFA (6 chiffres)" value={mfa} onChange={e=>setMfa(e.target.value)} maxLength={6}/>}{err&&<div className="text-red-300 text-sm bg-red-500/20 px-3 py-2 rounded-lg">{err}</div>}<button className="w-full py-3 bg-indigo-600 hover:bg-indigo-500 text-white font-semibold rounded-xl transition-all disabled:opacity-50" type="submit" disabled={loading}>{loading?"Connexion…":mfaReq?"Vérifier MFA":"Se connecter"}</button></form><p className="mt-6 text-center text-white/30 text-xs">© 2025 Africa Ascent Foundation · Réf: AA-2025-IoT-UNIFIED-ARCH-001</p></div></div>);
}
