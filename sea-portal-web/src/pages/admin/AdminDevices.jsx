import React,{useState,useEffect} from "react";
import DataTable from "../../components/common/DataTable";
import {fmt} from "../../utils/format";
import axios from "axios";
const DEMO=[{device_id:"d1",device_name:"STM32G4_SolarNode_001",site_id:"micro_01",module:"SolarWatch",status:"ACTIVE",firmware_version:"1.1.0",lorawan_dev_eui:"AABBCCDD00000001",last_seen_at:new Date().toISOString()},{device_id:"d2",device_name:"STM32G4_GridSensor_012",site_id:"grid_lome_03",module:"GridWatch",status:"ACTIVE",firmware_version:"1.0.0",lorawan_dev_eui:"AABBCCDD00000002",last_seen_at:new Date().toISOString()}];
export default function AdminDevices(){
  const[devices,setDevices]=useState(DEMO);const[loading,setLoading]=useState(false);
  useEffect(()=>{axios.get("http://localhost:8081/api/v1/devices").then(r=>setDevices(r.data.devices||DEMO)).catch(()=>{});},[]);
  const cols=[{key:"device_name",label:"Nom"},{key:"site_id",label:"Site"},{key:"module",label:"Module"},{key:"status",label:"Statut",render:v=><span className={`text-xs px-2 py-0.5 rounded font-medium ${v==="ACTIVE"?"bg-green-500/20 text-green-400":"bg-red-500/20 text-red-400"}`}>{v}</span>},{key:"firmware_version",label:"Firmware"},{key:"lorawan_dev_eui",label:"DevEUI",render:v=>fmt.devEui(v)},{key:"last_seen_at",label:"Dernière activité",render:v=>fmt.date(v)}];
  return(<div className="p-6 space-y-6"><h1 className="text-2xl font-bold text-white">📡 Devices IoT — Registry LoRaWAN OTAA</h1><DataTable columns={cols} rows={devices} loading={loading}/></div>);
}
