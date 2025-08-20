
import requests
from geopy.distance import geodesic

def get_ip_location():
    try:
        res=requests.get('https://ipinfo.io/json', timeout=5)
        data=res.json();lat,lon=map(float, data.get('loc','0,0').split(','))
        return {'city':data.get('city','Unknown'),'lat':lat,'lon':lon,'postal':data.get('postal','')}
    except Exception:
        return {'city':'Unknown','lat':0.0,'lon':0.0,'postal':''}

def distance_km(a,b): return geodesic(a,b).km

def nearest_ngo(hotel_latlon, ngo_rows, max_km=None, accepts_cooked=True):
    c=[]
    for r in ngo_rows:
        if accepts_cooked and not r.get('accepts_cooked',True): continue
        d=distance_km(hotel_latlon,(r['lat'], r['lon']))
        if (max_km is None or d<=max_km): c.append((d,r))
    if not c: return None, None
    c.sort(key=lambda x:(x[0], -float(x[1].get('rating',0))))
    return c[0]
