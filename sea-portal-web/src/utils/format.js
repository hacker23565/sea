export const fmt={
  pct:(v,d=1)=>v!=null?`${(v*100).toFixed(d)}%`:"—",
  num:(v,d=1,u="")=>v!=null?`${Number(v).toFixed(d)}${u?" "+u:""}`:"—",
  date:(iso)=>iso?new Date(iso).toLocaleString("fr-FR",{day:"2-digit",month:"2-digit",year:"2-digit",hour:"2-digit",minute:"2-digit"}):"—",
  devEui:(s)=>s?s.match(/.{2}/g)?.join(":"):"—",
  prColor:(pr)=>pr>=0.80?"text-green-400":pr>=0.70?"text-yellow-400":"text-red-400",
};
