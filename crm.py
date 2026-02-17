import streamlit as st
import hashlib
import json
import pandas as pd
import os
from datetime import datetime
from dotenv import load_dotenv
from sqlalchemy import create_engine, Column, Integer, String, Text, inspect, text, func
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# --------------------------------------------------
# Init
# --------------------------------------------------
load_dotenv()

DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///crm.db')
if DATABASE_URL.startswith('postgres://'):
    DATABASE_URL = DATABASE_URL.replace('postgres://', 'postgresql://', 1)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    pool_recycle=3600,
    echo=False
)
Base = declarative_base()

# --------------------------------------------------
# Models
# --------------------------------------------------
class CRMUser(Base):
    __tablename__ = 'crm_users'
    id            = Column(Integer, primary_key=True, autoincrement=True)
    username      = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role          = Column(String(50), default='admin')
    created_at    = Column(String(255))
    last_login    = Column(String(255))

class Club(Base):
    __tablename__ = 'crm_clubs'
    id            = Column(Integer, primary_key=True, autoincrement=True)
    name          = Column(String(255), nullable=False)
    contact_name  = Column(String(255))
    email         = Column(String(255))
    phone         = Column(String(100))
    address       = Column(String(500))
    status        = Column(String(50), default='Active')   # Active / Inactive / Lead
    notes         = Column(Text)
    created_at    = Column(String(255))
    updated_at    = Column(String(255))

class Advertiser(Base):
    __tablename__ = 'crm_advertisers'
    id            = Column(Integer, primary_key=True, autoincrement=True)
    company       = Column(String(255), nullable=False)
    contact_name  = Column(String(255))
    email         = Column(String(255))
    phone         = Column(String(100))
    package       = Column(String(255))   # e.g. Full Page, Half Page, Digital
    status        = Column(String(50), default='Active')
    notes         = Column(Text)
    created_at    = Column(String(255))
    updated_at    = Column(String(255))

class Contact(Base):
    __tablename__ = 'crm_contacts'
    id            = Column(Integer, primary_key=True, autoincrement=True)
    first_name    = Column(String(255), nullable=False)
    last_name     = Column(String(255))
    role          = Column(String(255))   # e.g. Editor, Photographer, Volunteer
    email         = Column(String(255))
    phone         = Column(String(100))
    organisation  = Column(String(255))
    status        = Column(String(50), default='Active')
    notes         = Column(Text)
    created_at    = Column(String(255))
    updated_at    = Column(String(255))

class Subscriber(Base):
    __tablename__ = 'crm_subscribers'
    id            = Column(Integer, primary_key=True, autoincrement=True)
    first_name    = Column(String(255), nullable=False)
    last_name     = Column(String(255))
    email         = Column(String(255))
    phone         = Column(String(100))
    suburb        = Column(String(255))
    sub_type      = Column(String(100), default='Print')   # Print / Digital / Both
    status        = Column(String(50), default='Active')
    notes         = Column(Text)
    created_at    = Column(String(255))
    updated_at    = Column(String(255))

class ActivityLog(Base):
    __tablename__ = 'crm_activity_log'
    id            = Column(Integer, primary_key=True, autoincrement=True)
    entity_type   = Column(String(100))   # Club / Advertiser / Contact / Subscriber
    entity_id     = Column(Integer)
    entity_name   = Column(String(255))
    action        = Column(String(100))   # Created / Updated / Note Added / Deleted
    detail        = Column(Text)
    performed_by  = Column(String(255))
    performed_at  = Column(String(255))

# --------------------------------------------------
# Migration
# --------------------------------------------------
def run_migrations():
    try:
        Base.metadata.create_all(engine)
        print("✅ CRM tables ready")
    except Exception as e:
        print(f"Migration error: {e}")

run_migrations()
SessionLocal = sessionmaker(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        return db
    except Exception as e:
        db.close()
        raise e

# --------------------------------------------------
# Default admin
# --------------------------------------------------
def create_default_admin():
    db = get_db()
    try:
        if not db.query(CRMUser).filter_by(username="admin").first():
            db.add(CRMUser(
                username="admin",
                password_hash=hashlib.sha256("admin123".encode()).hexdigest(),
                role="admin",
                created_at=datetime.utcnow().isoformat()
            ))
            db.commit()
    except Exception as e:
        db.rollback()
    finally:
        db.close()

create_default_admin()

# --------------------------------------------------
# Auth
# --------------------------------------------------
def hash_password(p): return hashlib.sha256(p.encode()).hexdigest()

def verify_login(username, password):
    db = get_db()
    try:
        user = db.query(CRMUser).filter_by(username=username, password_hash=hash_password(password)).first()
        if user:
            user.last_login = datetime.utcnow().isoformat()
            db.commit()
            return {"id": user.id, "username": user.username, "role": user.role}
        return None
    except:
        return None
    finally:
        db.close()

# --------------------------------------------------
# Activity logger
# --------------------------------------------------
def log_activity(entity_type, entity_id, entity_name, action, detail=""):
    db = get_db()
    try:
        db.add(ActivityLog(
            entity_type=entity_type, entity_id=entity_id, entity_name=entity_name,
            action=action, detail=detail,
            performed_by=st.session_state.get("user", {}).get("username", "system"),
            performed_at=datetime.utcnow().isoformat()
        ))
        db.commit()
    except:
        db.rollback()
    finally:
        db.close()

# --------------------------------------------------
# Page Config & CSS
# --------------------------------------------------
st.set_page_config(
    page_title="SA Footballer CRM",
    page_icon="🏈",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .stApp { background: linear-gradient(135deg, #0f172a 0%, #1e293b 60%, #0f2027 100%); }
    .block-container { padding-top: 2rem; padding-bottom: 2rem; max-width: 1400px; }

    /* ── Sidebar ── */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1e293b 0%, #0f172a 100%);
    }
    section[data-testid="stSidebar"] > div { background: transparent; }
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] span { color: #ffffff !important; }
    section[data-testid="stSidebar"] div[role="radiogroup"] label {
        background: rgba(255,255,255,0.08);
        padding: 0.7rem 1rem; border-radius: 10px;
        margin: 0.25rem 0; transition: all 0.25s ease;
        color: #ffffff !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
        background: rgba(59,130,246,0.3); transform: translateX(4px);
    }

    /* ── Headings ── */
    h1 { color: #ffffff !important; font-weight: 800 !important; }
    h2 { color: #ffffff !important; font-weight: 700 !important;
         border-bottom: 2px solid rgba(255,255,255,0.15); padding-bottom: 0.5rem; }
    h3 { color: #e2e8f0 !important; font-weight: 600 !important; }

    /* ── Metric cards ── */
    div[data-testid="metric-container"] {
        background: rgba(255,255,255,0.07);
        border: 1px solid rgba(255,255,255,0.12);
        border-radius: 14px; padding: 1.25rem;
        transition: all 0.3s ease;
    }
    div[data-testid="metric-container"]:hover {
        background: rgba(59,130,246,0.15);
        border-color: rgba(59,130,246,0.4);
        transform: translateY(-4px);
    }
    div[data-testid="stMetricValue"] { color: #60a5fa !important; font-weight: 800 !important; }
    div[data-testid="stMetricLabel"] { color: #94a3b8 !important; text-transform: uppercase; font-size: 0.8rem !important; }

    /* ── Inputs ── */
    .stTextInput > div > div > input,
    .stTextArea textarea,
    .stSelectbox > div > div {
        background-color: #1e293b !important; color: #e2e8f0 !important;
        border: 1px solid rgba(255,255,255,0.15) !important; border-radius: 10px;
    }
    .stTextInput > div > div > input::placeholder { color: #64748b !important; }
    .stTextInput > div > div > input:focus,
    .stTextArea textarea:focus {
        border-color: #3b82f6 !important;
        box-shadow: 0 0 0 3px rgba(59,130,246,0.2) !important;
    }
    .stTextInput > label, .stTextArea > label,
    .stSelectbox > label { color: #94a3b8 !important; font-size: 0.85rem !important; font-weight: 600; }

    /* ── Expanders ── */
    div[data-testid="stExpander"] {
        background: rgba(255,255,255,0.05) !important;
        border: 1px solid rgba(255,255,255,0.1) !important;
        border-radius: 12px; margin: 0.4rem 0;
    }
    div[data-testid="stExpander"]:hover { border-color: rgba(59,130,246,0.4) !important; }
    div[data-testid="stExpander"] summary,
    div[data-testid="stExpander"] p,
    div[data-testid="stExpander"] span,
    div[data-testid="stExpander"] strong,
    div[data-testid="stExpander"] label { color: #e2e8f0 !important; }
    div[data-testid="stExpander"] .stTextInput > div > div > input,
    div[data-testid="stExpander"] .stTextArea textarea,
    div[data-testid="stExpander"] .stSelectbox > div > div {
        background-color: #0f172a !important; color: #e2e8f0 !important;
    }
    div[data-testid="stExpander"] .stTextInput > label,
    div[data-testid="stExpander"] .stTextArea > label,
    div[data-testid="stExpander"] .stSelectbox > label { color: #94a3b8 !important; }

    /* ── Buttons ── */
    .stButton > button {
        background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
        color: white !important; border: none; border-radius: 10px;
        font-weight: 600; transition: all 0.25s ease;
        box-shadow: 0 4px 14px rgba(59,130,246,0.35);
    }
    .stButton > button:hover {
        background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
        transform: translateY(-2px); box-shadow: 0 6px 20px rgba(59,130,246,0.5);
    }
    .stDownloadButton > button {
        background: linear-gradient(135deg, #10b981 0%, #059669 100%) !important;
        color: white !important; border: none !important; border-radius: 10px;
        font-weight: 600;
    }

    /* ── Dataframe ── */
    div[data-testid="stDataFrame"] {
        background: rgba(255,255,255,0.04); border-radius: 12px;
        border: 1px solid rgba(255,255,255,0.08);
    }

    /* ── Alerts ── */
    .stSuccess { background: rgba(16,185,129,0.15) !important; color: #6ee7b7 !important; border-left-color: #10b981 !important; }
    .stInfo    { background: rgba(59,130,246,0.15) !important; color: #93c5fd !important; border-left-color: #3b82f6 !important; }
    .stWarning { background: rgba(245,158,11,0.15) !important; color: #fde68a !important; border-left-color: #f59e0b !important; }
    .stError   { background: rgba(239,68,68,0.15) !important;  color: #fca5a5 !important; border-left-color: #ef4444 !important; }

    /* ── Status badges ── */
    .status-active   { background:#10b981; color:white; padding:0.2rem 0.7rem; border-radius:20px; font-size:0.78rem; font-weight:700; }
    .status-inactive { background:#6b7280; color:white; padding:0.2rem 0.7rem; border-radius:20px; font-size:0.78rem; font-weight:700; }
    .status-lead     { background:#f59e0b; color:white; padding:0.2rem 0.7rem; border-radius:20px; font-size:0.78rem; font-weight:700; }

    /* ── Record card ── */
    .record-card {
        background: rgba(255,255,255,0.06);
        border: 1px solid rgba(255,255,255,0.1);
        border-radius: 14px; padding: 1.2rem 1.5rem;
        margin-bottom: 0.75rem; transition: all 0.25s ease;
    }
    .record-card:hover { border-color: rgba(59,130,246,0.4); background: rgba(59,130,246,0.08); }

    /* ── Search box ── */
    .stTextInput.search > div > div > input {
        border-radius: 30px !important; padding-left: 1rem !important;
    }

    /* ── Login card ── */
    .login-wrap {
        background: rgba(255,255,255,0.06);
        border: 1px solid rgba(255,255,255,0.12);
        border-radius: 20px; padding: 3rem;
        box-shadow: 0 20px 60px rgba(0,0,0,0.5);
    }

    hr { border-color: rgba(255,255,255,0.1) !important; }
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# Login Page
# --------------------------------------------------
def login_page():
    col1, col2, col3 = st.columns([1, 1.4, 1])
    with col2:
        try:
            st.image("assets/logo.png", width=180)
        except:
            st.markdown("<h2 style='text-align:center'>🏈</h2>", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<div class="login-wrap">', unsafe_allow_html=True)
        st.markdown("## 🔐 CRM Login")
        st.markdown("<p style='color:#94a3b8'>South Australian Footballer · CRM System</p>", unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)

        username = st.text_input("👤 Username", placeholder="Enter username")
        password = st.text_input("🔒 Password", type="password", placeholder="Enter password")
        st.markdown("<br>", unsafe_allow_html=True)

        if st.button("🚀 Sign In", use_container_width=True):
            if username and password:
                user = verify_login(username, password)
                if user:
                    st.session_state.logged_in = True
                    st.session_state.user = user
                    st.success(f"✅ Welcome, {user['username']}!")
                    st.rerun()
                else:
                    st.error("❌ Invalid credentials")
            else:
                st.warning("⚠️ Please enter both fields")

        st.markdown('</div>', unsafe_allow_html=True)

def logout():
    st.session_state.logged_in = False
    st.session_state.user = None
    st.rerun()

# ==================================================
# OVERVIEW DASHBOARD
# ==================================================
def page_overview():
    st.header("📊 CRM Overview")
    st.markdown("<br>", unsafe_allow_html=True)

    db = get_db()
    try:
        clubs_total       = db.query(Club).count()
        clubs_active      = db.query(Club).filter_by(status="Active").count()
        ads_total         = db.query(Advertiser).count()
        ads_active        = db.query(Advertiser).filter_by(status="Active").count()
        contacts_total    = db.query(Contact).count()
        subs_total        = db.query(Subscriber).count()
        subs_active       = db.query(Subscriber).filter_by(status="Active").count()
        recent_activity   = db.query(ActivityLog).order_by(ActivityLog.id.desc()).limit(8).all()
    finally:
        db.close()

    # Summary metrics
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("🏈 Clubs / Teams",       f"{clubs_active} active",    f"{clubs_total} total")
    col2.metric("📣 Advertisers",          f"{ads_active} active",      f"{ads_total} total")
    col3.metric("👤 Contacts / Staff",     contacts_total)
    col4.metric("📬 Subscribers",          f"{subs_active} active",     f"{subs_total} total")

    st.markdown("<br>", unsafe_allow_html=True)
    st.divider()

    col_left, col_right = st.columns([1.6, 1])

    with col_left:
        st.subheader("🕒 Recent Activity")
        st.markdown("<br>", unsafe_allow_html=True)
        if not recent_activity:
            st.info("📭 No activity yet — add some records to get started.")
        for a in recent_activity:
            icon = {"Club":"🏈","Advertiser":"📣","Contact":"👤","Subscriber":"📬"}.get(a.entity_type, "📋")
            colour = {"Created":"#10b981","Updated":"#3b82f6","Note Added":"#f59e0b","Deleted":"#ef4444"}.get(a.action,"#94a3b8")
            st.markdown(f"""
            <div class="record-card" style="padding:0.9rem 1.2rem;">
                <span style="font-size:1.1rem;">{icon}</span>
                &nbsp;<strong style="color:#e2e8f0;">{a.entity_name}</strong>
                &nbsp;<span style="background:{colour};color:white;padding:0.15rem 0.6rem;
                border-radius:12px;font-size:0.75rem;font-weight:700;">{a.action}</span>
                <br>
                <span style="color:#64748b;font-size:0.8rem;">
                    {a.entity_type} · {a.performed_by} · {a.performed_at[:16] if a.performed_at else ''}
                </span>
                {"<br><span style='color:#94a3b8;font-size:0.82rem;'>" + a.detail + "</span>" if a.detail else ""}
            </div>
            """, unsafe_allow_html=True)

    with col_right:
        st.subheader("📈 Quick Stats")
        st.markdown("<br>", unsafe_allow_html=True)

        db2 = get_db()
        try:
            # Status breakdown - advertisers
            ad_statuses = db2.query(Advertiser.status, func.count(Advertiser.id))\
                             .group_by(Advertiser.status).all()
            if ad_statuses:
                st.markdown("**📣 Advertiser Status**")
                for status, count in ad_statuses:
                    cls = f"status-{status.lower()}"
                    st.markdown(f'<span class="{cls}">{status}</span> &nbsp; <strong style="color:#e2e8f0">{count}</strong>', unsafe_allow_html=True)
                st.markdown("<br>", unsafe_allow_html=True)

            # Subscriber types
            sub_types = db2.query(Subscriber.sub_type, func.count(Subscriber.id))\
                           .group_by(Subscriber.sub_type).all()
            if sub_types:
                st.markdown("**📬 Subscriber Types**")
                for stype, count in sub_types:
                    st.markdown(f"<span style='color:#94a3b8'>{stype}:</span> <strong style='color:#e2e8f0'>{count}</strong>", unsafe_allow_html=True)
        finally:
            db2.close()

# ==================================================
# GENERIC HELPERS
# ==================================================
def status_badge(status):
    cls = f"status-{status.lower()}" if status else "status-inactive"
    return f'<span class="{cls}">{status or "Unknown"}</span>'

def search_filter(records, query, fields):
    if not query:
        return records
    q = query.lower()
    return [r for r in records if any(q in str(getattr(r, f, "") or "").lower() for f in fields)]

# ==================================================
# CLUBS / TEAMS
# ==================================================
def page_clubs():
    st.header("🏈 Clubs & Teams")
    st.markdown("<br>", unsafe_allow_html=True)

    # ── Add new ──────────────────────────────────────
    with st.expander("➕ Add New Club / Team"):
        with st.form("add_club"):
            c1, c2 = st.columns(2)
            name         = c1.text_input("🏈 Club Name *")
            contact_name = c2.text_input("👤 Contact Name")
            email        = c1.text_input("📧 Email")
            phone        = c2.text_input("📞 Phone")
            address      = st.text_input("📍 Address")
            status       = st.selectbox("📌 Status", ["Active", "Lead", "Inactive"])
            notes        = st.text_area("📝 Notes", height=100)
            submitted    = st.form_submit_button("💾 Save Club", use_container_width=True)

        if submitted:
            if not name:
                st.error("⚠️ Club name is required")
            else:
                db = get_db()
                try:
                    club = Club(name=name, contact_name=contact_name, email=email,
                                phone=phone, address=address, status=status, notes=notes,
                                created_at=datetime.utcnow().isoformat(),
                                updated_at=datetime.utcnow().isoformat())
                    db.add(club)
                    db.commit()
                    log_activity("Club", club.id, name, "Created", f"Status: {status}")
                    st.success(f"✅ {name} added!")
                    st.rerun()
                except Exception as e:
                    db.rollback(); st.error(f"Error: {e}")
                finally:
                    db.close()

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Search & filter ──────────────────────────────
    col1, col2 = st.columns([3, 1])
    search = col1.text_input("🔍 Search clubs...", placeholder="Name, contact, email...", label_visibility="collapsed")
    filter_status = col2.selectbox("Status", ["All", "Active", "Lead", "Inactive"], label_visibility="collapsed")

    db = get_db()
    try:
        query = db.query(Club).order_by(Club.name)
        if filter_status != "All":
            query = query.filter_by(status=filter_status)
        clubs = query.all()
    finally:
        db.close()

    clubs = search_filter(clubs, search, ["name","contact_name","email","phone","address"])
    st.markdown(f"<p style='color:#64748b;font-size:0.9rem;'>{len(clubs)} record(s)</p>", unsafe_allow_html=True)

    # ── Records ──────────────────────────────────────
    for club in clubs:
        with st.expander(f"🏈 {club.name}  ·  {club.contact_name or ''}"):
            c1, c2, c3 = st.columns([2, 2, 1])
            with c1:
                st.markdown(f"**📧** {club.email or '—'}")
                st.markdown(f"**📞** {club.phone or '—'}")
                st.markdown(f"**📍** {club.address or '—'}")
            with c2:
                st.markdown(f"**Status:** {status_badge(club.status)}", unsafe_allow_html=True)
                st.markdown(f"**Added:** {club.created_at[:10] if club.created_at else '—'}")
                if club.notes:
                    st.markdown(f"**Notes:** {club.notes}")
            with c3:
                if st.button("✏️ Edit", key=f"edit_club_{club.id}", use_container_width=True):
                    st.session_state[f"editing_club_{club.id}"] = True
                if st.button("🗑️ Delete", key=f"del_club_{club.id}", use_container_width=True):
                    db = get_db()
                    try:
                        c = db.query(Club).filter_by(id=club.id).first()
                        if c:
                            log_activity("Club", club.id, club.name, "Deleted")
                            db.delete(c); db.commit()
                            st.success("✅ Deleted"); st.rerun()
                    finally:
                        db.close()

            # Add note
            note_key = f"note_club_{club.id}"
            note_text = st.text_input("💬 Add a note", key=note_key, placeholder="Type note and press Enter...")
            if note_text:
                if st.button("Save Note", key=f"savenote_club_{club.id}"):
                    db = get_db()
                    try:
                        c = db.query(Club).filter_by(id=club.id).first()
                        existing = c.notes or ""
                        timestamp = datetime.utcnow().strftime("%d %b %Y %H:%M")
                        c.notes = f"{existing}\n[{timestamp}] {note_text}".strip()
                        c.updated_at = datetime.utcnow().isoformat()
                        db.commit()
                        log_activity("Club", club.id, club.name, "Note Added", note_text)
                        st.success("✅ Note saved"); st.rerun()
                    finally:
                        db.close()

            # Inline edit form
            if st.session_state.get(f"editing_club_{club.id}"):
                st.divider()
                st.markdown("**✏️ Edit Record**")
                with st.form(f"edit_form_club_{club.id}"):
                    ec1, ec2 = st.columns(2)
                    new_name    = ec1.text_input("Club Name", value=club.name)
                    new_contact = ec2.text_input("Contact Name", value=club.contact_name or "")
                    new_email   = ec1.text_input("Email", value=club.email or "")
                    new_phone   = ec2.text_input("Phone", value=club.phone or "")
                    new_address = st.text_input("Address", value=club.address or "")
                    new_status  = st.selectbox("Status", ["Active", "Lead", "Inactive"],
                                               index=["Active","Lead","Inactive"].index(club.status) if club.status in ["Active","Lead","Inactive"] else 0)
                    new_notes   = st.text_area("Notes", value=club.notes or "")
                    save_edit   = st.form_submit_button("💾 Save Changes", use_container_width=True)

                if save_edit:
                    db = get_db()
                    try:
                        c = db.query(Club).filter_by(id=club.id).first()
                        c.name=new_name; c.contact_name=new_contact; c.email=new_email
                        c.phone=new_phone; c.address=new_address; c.status=new_status
                        c.notes=new_notes; c.updated_at=datetime.utcnow().isoformat()
                        db.commit()
                        log_activity("Club", club.id, new_name, "Updated")
                        st.session_state[f"editing_club_{club.id}"] = False
                        st.success("✅ Updated"); st.rerun()
                    finally:
                        db.close()

# ==================================================
# ADVERTISERS / SPONSORS
# ==================================================
def page_advertisers():
    st.header("📣 Advertisers & Sponsors")
    st.markdown("<br>", unsafe_allow_html=True)

    with st.expander("➕ Add New Advertiser / Sponsor"):
        with st.form("add_ad"):
            c1, c2 = st.columns(2)
            company      = c1.text_input("🏢 Company Name *")
            contact_name = c2.text_input("👤 Contact Name")
            email        = c1.text_input("📧 Email")
            phone        = c2.text_input("📞 Phone")
            package      = c1.text_input("📦 Ad Package", placeholder="Full Page / Half Page / Digital / Sponsor")
            status       = c2.selectbox("📌 Status", ["Active", "Lead", "Inactive"])
            notes        = st.text_area("📝 Notes", height=100)
            submitted    = st.form_submit_button("💾 Save Advertiser", use_container_width=True)

        if submitted:
            if not company:
                st.error("⚠️ Company name is required")
            else:
                db = get_db()
                try:
                    ad = Advertiser(company=company, contact_name=contact_name, email=email,
                                    phone=phone, package=package, status=status, notes=notes,
                                    created_at=datetime.utcnow().isoformat(),
                                    updated_at=datetime.utcnow().isoformat())
                    db.add(ad)
                    db.commit()
                    log_activity("Advertiser", ad.id, company, "Created", f"Package: {package}, Status: {status}")
                    st.success(f"✅ {company} added!")
                    st.rerun()
                except Exception as e:
                    db.rollback(); st.error(f"Error: {e}")
                finally:
                    db.close()

    st.markdown("<br>", unsafe_allow_html=True)
    col1, col2 = st.columns([3, 1])
    search        = col1.text_input("🔍 Search advertisers...", placeholder="Company, contact, package...", label_visibility="collapsed")
    filter_status = col2.selectbox("Status", ["All", "Active", "Lead", "Inactive"], label_visibility="collapsed")

    db = get_db()
    try:
        query = db.query(Advertiser).order_by(Advertiser.company)
        if filter_status != "All":
            query = query.filter_by(status=filter_status)
        advertisers = query.all()
    finally:
        db.close()

    advertisers = search_filter(advertisers, search, ["company","contact_name","email","phone","package"])
    st.markdown(f"<p style='color:#64748b;font-size:0.9rem;'>{len(advertisers)} record(s)</p>", unsafe_allow_html=True)

    for ad in advertisers:
        with st.expander(f"📣 {ad.company}  ·  {ad.package or ''}  ·  {ad.contact_name or ''}"):
            c1, c2, c3 = st.columns([2, 2, 1])
            with c1:
                st.markdown(f"**📧** {ad.email or '—'}")
                st.markdown(f"**📞** {ad.phone or '—'}")
                st.markdown(f"**📦 Package:** {ad.package or '—'}")
            with c2:
                st.markdown(f"**Status:** {status_badge(ad.status)}", unsafe_allow_html=True)
                st.markdown(f"**Added:** {ad.created_at[:10] if ad.created_at else '—'}")
                if ad.notes:
                    st.markdown(f"**Notes:** {ad.notes}")
            with c3:
                if st.button("✏️ Edit", key=f"edit_ad_{ad.id}", use_container_width=True):
                    st.session_state[f"editing_ad_{ad.id}"] = True
                if st.button("🗑️ Delete", key=f"del_ad_{ad.id}", use_container_width=True):
                    db = get_db()
                    try:
                        a = db.query(Advertiser).filter_by(id=ad.id).first()
                        if a:
                            log_activity("Advertiser", ad.id, ad.company, "Deleted")
                            db.delete(a); db.commit()
                            st.success("✅ Deleted"); st.rerun()
                    finally:
                        db.close()

            note_text = st.text_input("💬 Add a note", key=f"note_ad_{ad.id}", placeholder="Type note and press Enter...")
            if note_text:
                if st.button("Save Note", key=f"savenote_ad_{ad.id}"):
                    db = get_db()
                    try:
                        a = db.query(Advertiser).filter_by(id=ad.id).first()
                        existing = a.notes or ""
                        timestamp = datetime.utcnow().strftime("%d %b %Y %H:%M")
                        a.notes = f"{existing}\n[{timestamp}] {note_text}".strip()
                        a.updated_at = datetime.utcnow().isoformat()
                        db.commit()
                        log_activity("Advertiser", ad.id, ad.company, "Note Added", note_text)
                        st.success("✅ Note saved"); st.rerun()
                    finally:
                        db.close()

            if st.session_state.get(f"editing_ad_{ad.id}"):
                st.divider()
                st.markdown("**✏️ Edit Record**")
                with st.form(f"edit_form_ad_{ad.id}"):
                    ec1, ec2 = st.columns(2)
                    new_company = ec1.text_input("Company Name", value=ad.company)
                    new_contact = ec2.text_input("Contact Name", value=ad.contact_name or "")
                    new_email   = ec1.text_input("Email", value=ad.email or "")
                    new_phone   = ec2.text_input("Phone", value=ad.phone or "")
                    new_package = ec1.text_input("Ad Package", value=ad.package or "")
                    new_status  = ec2.selectbox("Status", ["Active","Lead","Inactive"],
                                                index=["Active","Lead","Inactive"].index(ad.status) if ad.status in ["Active","Lead","Inactive"] else 0)
                    new_notes   = st.text_area("Notes", value=ad.notes or "")
                    save_edit   = st.form_submit_button("💾 Save Changes", use_container_width=True)

                if save_edit:
                    db = get_db()
                    try:
                        a = db.query(Advertiser).filter_by(id=ad.id).first()
                        a.company=new_company; a.contact_name=new_contact; a.email=new_email
                        a.phone=new_phone; a.package=new_package; a.status=new_status
                        a.notes=new_notes; a.updated_at=datetime.utcnow().isoformat()
                        db.commit()
                        log_activity("Advertiser", ad.id, new_company, "Updated")
                        st.session_state[f"editing_ad_{ad.id}"] = False
                        st.success("✅ Updated"); st.rerun()
                    finally:
                        db.close()

# ==================================================
# CONTACTS / STAFF
# ==================================================
def page_contacts():
    st.header("👤 Contacts & Staff")
    st.markdown("<br>", unsafe_allow_html=True)

    with st.expander("➕ Add New Contact / Staff"):
        with st.form("add_contact"):
            c1, c2 = st.columns(2)
            first_name   = c1.text_input("👤 First Name *")
            last_name    = c2.text_input("Last Name")
            role         = c1.text_input("🎭 Role", placeholder="Editor / Photographer / Volunteer...")
            organisation = c2.text_input("🏢 Organisation / Club")
            email        = c1.text_input("📧 Email")
            phone        = c2.text_input("📞 Phone")
            status       = st.selectbox("📌 Status", ["Active", "Inactive", "Lead"])
            notes        = st.text_area("📝 Notes", height=80)
            submitted    = st.form_submit_button("💾 Save Contact", use_container_width=True)

        if submitted:
            if not first_name:
                st.error("⚠️ First name is required")
            else:
                db = get_db()
                try:
                    c = Contact(first_name=first_name, last_name=last_name, role=role,
                                organisation=organisation, email=email, phone=phone,
                                status=status, notes=notes,
                                created_at=datetime.utcnow().isoformat(),
                                updated_at=datetime.utcnow().isoformat())
                    db.add(c)
                    db.commit()
                    log_activity("Contact", c.id, f"{first_name} {last_name}", "Created", f"Role: {role}")
                    st.success(f"✅ {first_name} {last_name} added!")
                    st.rerun()
                except Exception as e:
                    db.rollback(); st.error(f"Error: {e}")
                finally:
                    db.close()

    st.markdown("<br>", unsafe_allow_html=True)
    col1, col2 = st.columns([3, 1])
    search        = col1.text_input("🔍 Search contacts...", placeholder="Name, role, org, email...", label_visibility="collapsed")
    filter_status = col2.selectbox("Status", ["All", "Active", "Inactive", "Lead"], label_visibility="collapsed")

    db = get_db()
    try:
        query = db.query(Contact).order_by(Contact.last_name, Contact.first_name)
        if filter_status != "All":
            query = query.filter_by(status=filter_status)
        contacts = query.all()
    finally:
        db.close()

    contacts = search_filter(contacts, search, ["first_name","last_name","role","organisation","email","phone"])
    st.markdown(f"<p style='color:#64748b;font-size:0.9rem;'>{len(contacts)} record(s)</p>", unsafe_allow_html=True)

    for ct in contacts:
        full_name = f"{ct.first_name} {ct.last_name or ''}".strip()
        with st.expander(f"👤 {full_name}  ·  {ct.role or ''}  ·  {ct.organisation or ''}"):
            c1, c2, c3 = st.columns([2, 2, 1])
            with c1:
                st.markdown(f"**📧** {ct.email or '—'}")
                st.markdown(f"**📞** {ct.phone or '—'}")
                st.markdown(f"**🏢** {ct.organisation or '—'}")
            with c2:
                st.markdown(f"**Status:** {status_badge(ct.status)}", unsafe_allow_html=True)
                st.markdown(f"**Role:** {ct.role or '—'}")
                if ct.notes:
                    st.markdown(f"**Notes:** {ct.notes}")
            with c3:
                if st.button("✏️ Edit", key=f"edit_ct_{ct.id}", use_container_width=True):
                    st.session_state[f"editing_ct_{ct.id}"] = True
                if st.button("🗑️ Delete", key=f"del_ct_{ct.id}", use_container_width=True):
                    db = get_db()
                    try:
                        c = db.query(Contact).filter_by(id=ct.id).first()
                        if c:
                            log_activity("Contact", ct.id, full_name, "Deleted")
                            db.delete(c); db.commit()
                            st.success("✅ Deleted"); st.rerun()
                    finally:
                        db.close()

            note_text = st.text_input("💬 Add a note", key=f"note_ct_{ct.id}", placeholder="Type note...")
            if note_text:
                if st.button("Save Note", key=f"savenote_ct_{ct.id}"):
                    db = get_db()
                    try:
                        c = db.query(Contact).filter_by(id=ct.id).first()
                        existing = c.notes or ""
                        timestamp = datetime.utcnow().strftime("%d %b %Y %H:%M")
                        c.notes = f"{existing}\n[{timestamp}] {note_text}".strip()
                        c.updated_at = datetime.utcnow().isoformat()
                        db.commit()
                        log_activity("Contact", ct.id, full_name, "Note Added", note_text)
                        st.success("✅ Note saved"); st.rerun()
                    finally:
                        db.close()

            if st.session_state.get(f"editing_ct_{ct.id}"):
                st.divider()
                st.markdown("**✏️ Edit Record**")
                with st.form(f"edit_form_ct_{ct.id}"):
                    ec1, ec2 = st.columns(2)
                    new_fn   = ec1.text_input("First Name", value=ct.first_name)
                    new_ln   = ec2.text_input("Last Name",  value=ct.last_name or "")
                    new_role = ec1.text_input("Role",       value=ct.role or "")
                    new_org  = ec2.text_input("Organisation",value=ct.organisation or "")
                    new_email= ec1.text_input("Email",      value=ct.email or "")
                    new_phone= ec2.text_input("Phone",      value=ct.phone or "")
                    new_status=st.selectbox("Status",["Active","Inactive","Lead"],
                                            index=["Active","Inactive","Lead"].index(ct.status) if ct.status in ["Active","Inactive","Lead"] else 0)
                    new_notes= st.text_area("Notes", value=ct.notes or "")
                    save_edit= st.form_submit_button("💾 Save Changes", use_container_width=True)

                if save_edit:
                    db = get_db()
                    try:
                        c = db.query(Contact).filter_by(id=ct.id).first()
                        c.first_name=new_fn; c.last_name=new_ln; c.role=new_role
                        c.organisation=new_org; c.email=new_email; c.phone=new_phone
                        c.status=new_status; c.notes=new_notes
                        c.updated_at=datetime.utcnow().isoformat()
                        db.commit()
                        log_activity("Contact", ct.id, f"{new_fn} {new_ln}", "Updated")
                        st.session_state[f"editing_ct_{ct.id}"] = False
                        st.success("✅ Updated"); st.rerun()
                    finally:
                        db.close()

# ==================================================
# SUBSCRIBERS / READERS
# ==================================================
def page_subscribers():
    st.header("📬 Subscribers & Readers")
    st.markdown("<br>", unsafe_allow_html=True)

    with st.expander("➕ Add New Subscriber"):
        with st.form("add_sub"):
            c1, c2 = st.columns(2)
            first_name = c1.text_input("👤 First Name *")
            last_name  = c2.text_input("Last Name")
            email      = c1.text_input("📧 Email")
            phone      = c2.text_input("📞 Phone")
            suburb     = c1.text_input("📍 Suburb")
            sub_type   = c2.selectbox("📦 Subscription Type", ["Print", "Digital", "Both"])
            status     = st.selectbox("📌 Status", ["Active", "Inactive", "Lead"])
            notes      = st.text_area("📝 Notes", height=80)
            submitted  = st.form_submit_button("💾 Save Subscriber", use_container_width=True)

        if submitted:
            if not first_name:
                st.error("⚠️ First name is required")
            else:
                db = get_db()
                try:
                    s = Subscriber(first_name=first_name, last_name=last_name, email=email,
                                   phone=phone, suburb=suburb, sub_type=sub_type,
                                   status=status, notes=notes,
                                   created_at=datetime.utcnow().isoformat(),
                                   updated_at=datetime.utcnow().isoformat())
                    db.add(s)
                    db.commit()
                    log_activity("Subscriber", s.id, f"{first_name} {last_name}", "Created", f"Type: {sub_type}")
                    st.success(f"✅ {first_name} {last_name} added!")
                    st.rerun()
                except Exception as e:
                    db.rollback(); st.error(f"Error: {e}")
                finally:
                    db.close()

    st.markdown("<br>", unsafe_allow_html=True)

    # Bulk CSV import
    with st.expander("📥 Bulk Import Subscribers via CSV"):
        st.markdown("<p style='color:#94a3b8;font-size:0.85rem;'>CSV must have columns: <code>first_name, last_name, email, phone, suburb, sub_type, status</code></p>", unsafe_allow_html=True)
        uploaded = st.file_uploader("Upload CSV", type=["csv"])
        if uploaded:
            try:
                df = pd.read_csv(uploaded)
                st.dataframe(df.head(5), use_container_width=True)
                if st.button("📥 Import All Rows", use_container_width=True):
                    db = get_db()
                    count = 0
                    try:
                        for _, row in df.iterrows():
                            s = Subscriber(
                                first_name=str(row.get("first_name","")),
                                last_name=str(row.get("last_name","")),
                                email=str(row.get("email","")),
                                phone=str(row.get("phone","")),
                                suburb=str(row.get("suburb","")),
                                sub_type=str(row.get("sub_type","Print")),
                                status=str(row.get("status","Active")),
                                created_at=datetime.utcnow().isoformat(),
                                updated_at=datetime.utcnow().isoformat()
                            )
                            db.add(s)
                            count += 1
                        db.commit()
                        st.success(f"✅ Imported {count} subscribers!")
                        st.rerun()
                    except Exception as e:
                        db.rollback(); st.error(f"Import error: {e}")
                    finally:
                        db.close()
            except Exception as e:
                st.error(f"CSV error: {e}")

    st.markdown("<br>", unsafe_allow_html=True)

    col1, col2, col3 = st.columns([2, 1, 1])
    search        = col1.text_input("🔍 Search subscribers...", placeholder="Name, email, suburb...", label_visibility="collapsed")
    filter_status = col2.selectbox("Status", ["All", "Active", "Inactive", "Lead"], label_visibility="collapsed")
    filter_type   = col3.selectbox("Type",   ["All", "Print", "Digital", "Both"], label_visibility="collapsed")

    db = get_db()
    try:
        query = db.query(Subscriber).order_by(Subscriber.last_name, Subscriber.first_name)
        if filter_status != "All":
            query = query.filter_by(status=filter_status)
        if filter_type != "All":
            query = query.filter_by(sub_type=filter_type)
        subscribers = query.all()
    finally:
        db.close()

    subscribers = search_filter(subscribers, search, ["first_name","last_name","email","phone","suburb"])
    st.markdown(f"<p style='color:#64748b;font-size:0.9rem;'>{len(subscribers)} record(s)</p>", unsafe_allow_html=True)

    # Export button
    if subscribers:
        export_data = [{
            "First Name": s.first_name, "Last Name": s.last_name,
            "Email": s.email, "Phone": s.phone, "Suburb": s.suburb,
            "Type": s.sub_type, "Status": s.status
        } for s in subscribers]
        df_export = pd.DataFrame(export_data)
        st.download_button(
            "📥 Export Filtered List (CSV)", data=df_export.to_csv(index=False),
            file_name=f"subscribers_{datetime.utcnow().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )

    st.markdown("<br>", unsafe_allow_html=True)

    for sub in subscribers:
        full_name = f"{sub.first_name} {sub.last_name or ''}".strip()
        with st.expander(f"📬 {full_name}  ·  {sub.sub_type}  ·  {sub.suburb or ''}"):
            c1, c2, c3 = st.columns([2, 2, 1])
            with c1:
                st.markdown(f"**📧** {sub.email or '—'}")
                st.markdown(f"**📞** {sub.phone or '—'}")
                st.markdown(f"**📍** {sub.suburb or '—'}")
            with c2:
                st.markdown(f"**Status:** {status_badge(sub.status)}", unsafe_allow_html=True)
                st.markdown(f"**Type:** {sub.sub_type}")
                if sub.notes:
                    st.markdown(f"**Notes:** {sub.notes}")
            with c3:
                if st.button("✏️ Edit", key=f"edit_sub_{sub.id}", use_container_width=True):
                    st.session_state[f"editing_sub_{sub.id}"] = True
                if st.button("🗑️ Delete", key=f"del_sub_{sub.id}", use_container_width=True):
                    db = get_db()
                    try:
                        s = db.query(Subscriber).filter_by(id=sub.id).first()
                        if s:
                            log_activity("Subscriber", sub.id, full_name, "Deleted")
                            db.delete(s); db.commit()
                            st.success("✅ Deleted"); st.rerun()
                    finally:
                        db.close()

            note_text = st.text_input("💬 Add a note", key=f"note_sub_{sub.id}", placeholder="Type note...")
            if note_text:
                if st.button("Save Note", key=f"savenote_sub_{sub.id}"):
                    db = get_db()
                    try:
                        s = db.query(Subscriber).filter_by(id=sub.id).first()
                        existing = s.notes or ""
                        timestamp = datetime.utcnow().strftime("%d %b %Y %H:%M")
                        s.notes = f"{existing}\n[{timestamp}] {note_text}".strip()
                        s.updated_at = datetime.utcnow().isoformat()
                        db.commit()
                        log_activity("Subscriber", sub.id, full_name, "Note Added", note_text)
                        st.success("✅ Note saved"); st.rerun()
                    finally:
                        db.close()

            if st.session_state.get(f"editing_sub_{sub.id}"):
                st.divider()
                st.markdown("**✏️ Edit Record**")
                with st.form(f"edit_form_sub_{sub.id}"):
                    ec1, ec2 = st.columns(2)
                    new_fn     = ec1.text_input("First Name", value=sub.first_name)
                    new_ln     = ec2.text_input("Last Name",  value=sub.last_name or "")
                    new_email  = ec1.text_input("Email",      value=sub.email or "")
                    new_phone  = ec2.text_input("Phone",      value=sub.phone or "")
                    new_suburb = ec1.text_input("Suburb",     value=sub.suburb or "")
                    new_type   = ec2.selectbox("Type",["Print","Digital","Both"],
                                               index=["Print","Digital","Both"].index(sub.sub_type) if sub.sub_type in ["Print","Digital","Both"] else 0)
                    new_status = st.selectbox("Status",["Active","Inactive","Lead"],
                                              index=["Active","Inactive","Lead"].index(sub.status) if sub.status in ["Active","Inactive","Lead"] else 0)
                    new_notes  = st.text_area("Notes", value=sub.notes or "")
                    save_edit  = st.form_submit_button("💾 Save Changes", use_container_width=True)

                if save_edit:
                    db = get_db()
                    try:
                        s = db.query(Subscriber).filter_by(id=sub.id).first()
                        s.first_name=new_fn; s.last_name=new_ln; s.email=new_email
                        s.phone=new_phone; s.suburb=new_suburb; s.sub_type=new_type
                        s.status=new_status; s.notes=new_notes
                        s.updated_at=datetime.utcnow().isoformat()
                        db.commit()
                        log_activity("Subscriber", sub.id, f"{new_fn} {new_ln}", "Updated")
                        st.session_state[f"editing_sub_{sub.id}"] = False
                        st.success("✅ Updated"); st.rerun()
                    finally:
                        db.close()

# ==================================================
# ACTIVITY LOG
# ==================================================
def page_activity():
    st.header("📋 Activity Log")
    st.markdown("<br>", unsafe_allow_html=True)

    col1, col2, col3 = st.columns([2, 1, 1])
    search       = col1.text_input("🔍 Search log...", placeholder="Name, action, user...", label_visibility="collapsed")
    filter_type  = col2.selectbox("Entity", ["All","Club","Advertiser","Contact","Subscriber"], label_visibility="collapsed")
    filter_action= col3.selectbox("Action", ["All","Created","Updated","Note Added","Deleted"], label_visibility="collapsed")

    db = get_db()
    try:
        query = db.query(ActivityLog).order_by(ActivityLog.id.desc())
        if filter_type != "All":
            query = query.filter_by(entity_type=filter_type)
        if filter_action != "All":
            query = query.filter_by(action=filter_action)
        logs = query.limit(200).all()
    finally:
        db.close()

    if search:
        q = search.lower()
        logs = [l for l in logs if q in (l.entity_name or "").lower()
                or q in (l.action or "").lower()
                or q in (l.performed_by or "").lower()
                or q in (l.detail or "").lower()]

    st.markdown(f"<p style='color:#64748b;font-size:0.9rem;'>{len(logs)} log entries</p>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    colour_map = {"Created":"#10b981","Updated":"#3b82f6","Note Added":"#f59e0b","Deleted":"#ef4444"}
    icon_map   = {"Club":"🏈","Advertiser":"📣","Contact":"👤","Subscriber":"📬"}

    for log in logs:
        colour = colour_map.get(log.action, "#64748b")
        icon   = icon_map.get(log.entity_type, "📋")
        st.markdown(f"""
        <div class="record-card" style="padding:0.85rem 1.2rem;">
            <div style="display:flex; align-items:center; gap:0.75rem; flex-wrap:wrap;">
                <span style="font-size:1.1rem;">{icon}</span>
                <strong style="color:#e2e8f0;">{log.entity_name or '—'}</strong>
                <span style="background:{colour};color:white;padding:0.15rem 0.65rem;
                    border-radius:12px;font-size:0.75rem;font-weight:700;">{log.action}</span>
                <span style="color:#475569;font-size:0.8rem;">{log.entity_type}</span>
                <span style="color:#334155;font-size:0.8rem;margin-left:auto;">
                    👤 {log.performed_by} · {log.performed_at[:16] if log.performed_at else ''}
                </span>
            </div>
            {"<p style='color:#94a3b8;font-size:0.82rem;margin:0.4rem 0 0 2rem;'>" + log.detail + "</p>" if log.detail else ""}
        </div>
        """, unsafe_allow_html=True)

    if not logs:
        st.info("📭 No activity log entries yet.")

# ==================================================
# MAIN APP
# ==================================================
def main_app():
    with st.sidebar:
        try:
            st.image("assets/logo.png", width=140)
        except:
            st.markdown("### 🏈 SA Footballer")
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(f"**👤** {st.session_state.user['username']}")
        st.markdown(f"**Role:** {st.session_state.user['role'].upper()}")
        st.divider()

        page = st.radio("Navigate", [
            "📊 Overview",
            "🏈 Clubs & Teams",
            "📣 Advertisers",
            "👤 Contacts & Staff",
            "📬 Subscribers",
            "📋 Activity Log",
        ], label_visibility="collapsed")

        st.divider()
        if st.button("🚪 Logout", use_container_width=True):
            logout()

    if page == "📊 Overview":
        page_overview()
    elif page == "🏈 Clubs & Teams":
        page_clubs()
    elif page == "📣 Advertisers":
        page_advertisers()
    elif page == "👤 Contacts & Staff":
        page_contacts()
    elif page == "📬 Subscribers":
        page_subscribers()
    elif page == "📋 Activity Log":
        page_activity()

# --------------------------------------------------
# Run
# --------------------------------------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if st.session_state.logged_in:
    main_app()
else:
    login_page()
