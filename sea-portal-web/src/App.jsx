import React,{Suspense,lazy} from "react";
import {BrowserRouter,Routes,Route,Navigate} from "react-router-dom";
import {QueryClient,QueryClientProvider} from "@tanstack/react-query";
import {useAuthStore} from "./store/authStore";
const LoginPage=lazy(()=>import("./pages/LoginPage"));
const AdminPortal=lazy(()=>import("./pages/admin/AdminPortal"));
const UserPortal=lazy(()=>import("./pages/user/UserPortal"));
const IAMPortal=lazy(()=>import("./pages/iam/IAMPortal"));
const qc=new QueryClient({defaultOptions:{queries:{staleTime:30000}}});
function PrivateRoute({children,role:req}){const{token,role}=useAuthStore();if(!token)return<Navigate to="/login" replace/>;if(req&&!req.includes(role))return<Navigate to="/portal" replace/>;return children;}
export default function App(){return(<QueryClientProvider client={qc}><BrowserRouter><Suspense fallback={<div className="flex h-screen items-center justify-center bg-gray-950 text-white text-xl">⚡ Chargement…</div>}><Routes><Route path="/login" element={<LoginPage/>}/><Route path="/admin/*" element={<PrivateRoute role={["ADMIN","OPERATOR"]}><AdminPortal/></PrivateRoute>}/><Route path="/portal/*" element={<PrivateRoute><UserPortal/></PrivateRoute>}/><Route path="/iam/*" element={<PrivateRoute role={["ADMIN"]}><IAMPortal/></PrivateRoute>}/><Route path="/" element={<Navigate to="/portal" replace/>}/></Routes></Suspense></BrowserRouter></QueryClientProvider>);}
