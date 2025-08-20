import streamlit as st
import pandas as pd
from datetime import datetime
from utils.location import get_ip_location, nearest_ngo
from utils.firebase import add_donation, list_donations, update_status
from utils.alert import send_email, send_sms
from models.spoilage import predict_safe
from dotenv import load_dotenv

load_dotenv()
st.set_page_config(page_title='Community Food Waste', page_icon='🍲', layout='wide')

# --- Header ---
st.markdown(
    """
    <style>
    .main-title {font-size:2.5rem;font-weight:700;color:#2E7D32;}
    .subtitle {font-size:1.2rem;color:#555;}
    .stTabs [data-baseweb="tab"] {font-size:1.1rem;}
    .stButton>button {background-color:#388e3c;color:white;}
    .stMetric {font-size:1.2rem;}
    </style>
    """, unsafe_allow_html=True
)
st.markdown('<div class="main-title">🍲 Community Food Waste Management & Redistribution (ML)</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Hotels + Home donors → Nearby NGOs smart matching (SDG 2)</div>', unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs(['📝 Donate Food','🏢 NGO Panel','📊 Admin Dashboard'])

@st.cache_data
def load_ngos():
    df = pd.read_csv('data/sample_ngos.csv')
    rows = df.to_dict(orient='records')
    for r in rows:
        r['accepts_cooked'] = str(r.get('accepts_cooked', 'False')).strip().lower() == 'true'
    return rows, df

ngos, ngos_df = load_ngos()

with tab1:
    st.header('Donor Form')
    st.info("Fill the form below to donate surplus food. Your donation will be matched with the nearest eligible NGO.")

    with st.form("donor_form"):
        colA, colB = st.columns(2)
        with colA:
            donor_type = st.selectbox('Who are you?', ['Hotel','Individual'])
            donor_name = st.text_input('Your Name / Hotel Name')
            phone = st.text_input('Phone (for pickup)')
            email = st.text_input('Email (optional)')
        with colB:
            mode = st.radio('Location Mode',['Auto (IP)','Manual PIN'], horizontal=True)
            if mode == 'Auto (IP)':
                loc = get_ip_location()
                st.info(f"Detected City: {loc['city']} | Lat/Lon: {loc['lat']}, {loc['lon']}")
                donor_lat, donor_lon, postal = loc['lat'], loc['lon'], loc['postal']
            else:
                postal = st.text_input('Enter PIN code or Area')
                donor_lat = st.number_input('Lat', value=0.0, format='%.6f')
                donor_lon = st.number_input('Lon', value=0.0, format='%.6f')
        food_type = st.text_input('Food Type (e.g., Rice, Curry, Chicken)')
        qty = st.number_input('Quantity (approx kg or plates)', min_value=0.0, step=0.5)
        today_date = datetime.now().date()
        cooked_time_only = st.time_input("Cooked Time (HH:MM)", value=datetime.now().time().replace(second=0, microsecond=0))
        cooked_time = datetime.combine(today_date, cooked_time_only).strftime("%Y-%m-%dT%H:%M")

        ambient = st.slider('Ambient Temperature (°C)', 15, 45, 30)
        photo = st.file_uploader('Food Photo (optional)', type=['jpg','jpeg','png'])
        submit = st.form_submit_button('Check Safety & Find NGO')

    if submit:
        safe, reason = predict_safe(food_type, cooked_time, ambient)
        if not safe:
            st.error('❌ Not safe: ' + reason)
        else:
            st.success('✅ Safe: ' + reason)
            max_km = st.slider('Max Distance (km)', 1, 15, 8)
            enriched = [
                {
                    'name': r.get('NGO_Name', ''),
                    'city': r.get('City', ''),
                    'accepts_cooked': r.get('accepts_cooked', False),
                    'contact_email': r.get('Email', ''),
                    'contact_phone': r.get('Contact', ''),
                    'lat': float(r.get('lat', 0.0)),
                    'lon': float(r.get('lon', 0.0)),
                    'rating': float(r.get('rating', 0)),
                    'max_distance_km': float(r.get('max_distance_km', 10))
                }
                for r in ngos
            ]
            result = nearest_ngo((donor_lat, donor_lon), enriched, max_km=max_km, accepts_cooked=True)
            if not result or not result[1]:
                st.warning('No NGO found in range.')
            else:
                dist, pick = result
                st.success(f"Nearest NGO: **{pick['name']}** at ~{dist:.1f} km (⭐ {pick.get('rating',0)})")
                donation = {
                    'user_id': phone or donor_name,
                    'donor_type': donor_type,
                    'donor_name': donor_name,
                    'phone': phone,
                    'email': email,
                    'postal': postal,
                    'lat': donor_lat,
                    'lon': donor_lon,
                    'food_type': food_type,
                    'quantity': qty,
                    'cooked_time': cooked_time,
                    'ambient': ambient,
                    'status': 'Pending',
                    'ngo_match': pick['name'],
                    'ngo_email': pick.get('contact_email',''),
                    'ngo_phone': pick.get('contact_phone','')
                }
                donation_id = add_donation(donation)
                st.session_state['last_donation_id'] = donation_id
                st.info('Donation ID: ' + donation_id)
                if pick.get('contact_email'):
                    ok, msg = send_email(pick['contact_email'], 'Food Donation Available', f"{donor_type} {donor_name} has {qty} units of {food_type}. Contact: {phone}.")
                    st.write('Email:', 'sent ✅' if ok else f'failed ❌ ({msg})')
                if pick.get('contact_phone'):
                    ok, msg = send_sms(pick['contact_phone'], f"Donation: {qty} {food_type} at PIN {postal}. Call {phone}.")
                    st.write('SMS:', 'sent ✅' if ok else f'failed ❌ ({msg})')

    st.divider()
    st.subheader('Your Donation History')
    uid = st.text_input('Enter your phone/user id', value='')
    if st.button('Load History'):
        rows = list_donations(user_id=uid) if uid else list_donations()
        st.dataframe(pd.DataFrame(rows) if rows else pd.DataFrame())

with tab2:
    st.header('NGO Panel')
    st.info("NGOs can view and manage assigned donations here.")
    ngo_phone = st.text_input('NGO Phone')
    if st.button('Load Assigned Donations'):
        rows = [r for r in list_donations() if r.get('ngo_phone') == ngo_phone]
        if rows:
            for r in rows:
                food_type = r.get('food_type', 'Unknown')
                quantity = r.get('quantity', 'Unknown')
                status = r.get('status', 'Unknown')
                donor_name = r.get('donor_name', 'Unknown')
                donation_id = r.get('id', None) or r.get('donation_id', None) or str(rows.index(r))
                with st.expander(f"{food_type} - {quantity} units | Status: {status} | Donor: {donor_name}"):
                    st.write(r)
                    c1, c2 = st.columns(2)
                    if donation_id and c1.button(f"Accept #{donation_id}", key=f"acc_{donation_id}"):
                        updated_donation = {**r, 'status': 'Accepted'}
                        required_fields = ['user_id', 'donor_type', 'donor_name', 'phone', 'email', 'postal', 'lat', 'lon', 'food_type', 'quantity', 'cooked_time', 'ambient', 'ngo_match', 'ngo_email', 'ngo_phone']
                        for field in required_fields:
                            if field not in updated_donation:
                                updated_donation[field] = ''
                        update_result = add_donation(updated_donation)
                        st.success(f"Donation #{donation_id} accepted!")
                    if donation_id and c2.button(f"Complete #{donation_id}", key=f"comp_{donation_id}"):
                        updated_donation = {**r, 'status': 'Completed'}
                        update_result = add_donation(updated_donation)
                        st.success(f"Donation #{donation_id} marked as completed!")
        else:
            st.info('No assigned donations.')

with tab3:
    st.header('Admin Dashboard')
    st.info("Overview of all donations and NGO master data.")
    all_rows = list_donations()
    df = pd.DataFrame(all_rows) if all_rows else pd.DataFrame(columns=['status'])
    a, b, c = st.columns(3)
    total = len(df)
    completed = int((df['status'] == 'Completed').sum()) if total else 0
    pending = int((df['status'] == 'Pending').sum()) if total else 0
    a.metric('Total Donations', total)
    b.metric('Completed', completed)
    c.metric('Pending', pending)
    st.write('Recent Donations')
    if total and 'created_at' in df.columns:
        st.dataframe(df.sort_values(by='created_at', ascending=False))
    else:
        st.dataframe(df)
    st.write('NGO Master (from CSV)')
    st.dataframe(ngos_df)
