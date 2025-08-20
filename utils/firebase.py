
import os, json, time
from pathlib import Path
from typing import Dict, Any, List

USE_FIREBASE=os.getenv('USE_FIREBASE','0')=='1'
if USE_FIREBASE:
    import firebase_admin
    from firebase_admin import credentials, firestore
    if not firebase_admin._apps:
        cred=credentials.ApplicationDefault()
        firebase_admin.initialize_app(cred)
    db=firestore.client()

LOCAL_DB=Path('data/local_db.json')

def _load_local():
    LOCAL_DB.parent.mkdir(parents=True, exist_ok=True)
    if not LOCAL_DB.exists(): LOCAL_DB.write_text(json.dumps({'donations':[],'ngos':[]}, indent=2))
    return json.loads(LOCAL_DB.read_text())

def _save_local(data): LOCAL_DB.write_text(json.dumps(data, indent=2))

def add_donation(d: Dict[str,Any])->str:
    d['created_at']=int(time.time())
    if USE_FIREBASE:
        ref=db.collection('donations').document(); ref.set(d); return ref.id
    data=_load_local(); d['id']=f"loc_{len(data['donations'])+1}"; data['donations'].append(d); _save_local(data); return d['id']

def list_donations(user_id=None)->List[Dict[str,Any]]:
    if USE_FIREBASE:
        q=db.collection('donations'); 
        if user_id: q=q.where('user_id','==',user_id)
        return [dict(doc.to_dict(), id=doc.id) for doc in q.stream()]
    data=_load_local(); rows=data['donations']; 
    if user_id: rows=[r for r in rows if r.get('user_id')==user_id]
    return rows

def update_status(donation_id:str, status:str):
    if USE_FIREBASE:
        db.collection('donations').document(donation_id).update({'status':status}); return True
    data=_load_local()
    for r in data['donations']:
        if r.get('id')==donation_id: r['status']=status; _save_local(data); return True
    return False
