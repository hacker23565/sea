import React from "react";
import {View,Text,StyleSheet,ScrollView} from "react-native";
export default function DashboardScreen(){
  return(<ScrollView style={s.container}><Text style={s.title}>⚡ SEA Platform Mobile</Text><Text style={s.sub}>12 modules sectoriels · Togo</Text></ScrollView>);
}
const s=StyleSheet.create({container:{flex:1,backgroundColor:"#030712",padding:20},title:{color:"white",fontSize:22,fontWeight:"bold"},sub:{color:"rgba(255,255,255,0.5)",marginTop:4}});
