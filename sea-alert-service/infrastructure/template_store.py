"""Alert — Templates bilingues FR/Éwé"""
TEMPLATES={"CRITICAL":{"fr":"🚨 SEA ALERTE CRITIQUE — {site_id}\n{message}","ewe":"🚨 SEA NYA GÃKAKA — {site_id}\n{message}"},"HIGH":{"fr":"⚠️ SEA Alerte Haute — {site_id}\n{message}","ewe":"⚠️ SEA Nya Gbã — {site_id}\n{message}"},"WARNING":{"fr":"⚡ SEA Avert. — {site_id}: {message}","ewe":"⚡ SEA Nya — {site_id}: {message}"},"INFO":{"fr":"ℹ️ SEA — {site_id}: {message}","ewe":"ℹ️ SEA — {site_id}: {message}"}}

def format_template(severity:str,lang:str,**kwargs)->str:
    tpl=TEMPLATES.get(severity,TEMPLATES["INFO"]).get(lang,"fr")
    try:return tpl.format(**{k:str(v) for k,v in kwargs.items()})
    except:return tpl
