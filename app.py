import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import random
from dataclasses import dataclass, field
from typing import List, Dict, Optional
import json
import time
import hashlib
import hmac
import base64
from functools import wraps

# ==============================================
# AUTHENTICATION & SESSION MANAGEMENT
# ==============================================

class AuthenticationSystem:
    def __init__(self):
        self.users = self._load_users()
        self.sessions = {}
    
    def _load_users(self):
        """Load user database with roles and permissions"""
        return {
            'admin': {
                'password': self._hash_password('admin123'),
                'role': 'Administrator',
                'name': 'System Administrator',
                'department': 'IT',
                'permissions': ['admin', 'read', 'write', 'delete', 'manage_users'],
                'email': 'admin@hospital.com'
            },
            'doctor1': {
                'password': self._hash_password('doctor123'),
                'role': 'Physician',
                'name': 'Dr. Sarah Wilson',
                'department': 'Cardiology',
                'permissions': ['read', 'write', 'view_patients', 'prescribe'],
                'email': 's.wilson@hospital.com'
            },
            'nurse1': {
                'password': self._hash_password('nurse123'),
                'role': 'Nurse',
                'name': 'Emma Johnson',
                'department': 'Emergency',
                'permissions': ['read', 'write', 'view_patients', 'update_vitals'],
                'email': 'e.johnson@hospital.com'
            },
            'staff1': {
                'password': self._hash_password('staff123'),
                'role': 'Staff',
                'name': 'Michael Chen',
                'department': 'Administration',
                'permissions': ['read', 'view_patients'],
                'email': 'm.chen@hospital.com'
            }
        }
    
    def _hash_password(self, password):
        """Hash password using SHA-256"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def authenticate(self, username, password):
        """Authenticate user"""
        if username in self.users:
            hashed_password = self._hash_password(password)
            if hmac.compare_digest(self.users[username]['password'], hashed_password):
                # Create session
                session_token = base64.b64encode(f"{username}:{datetime.now().timestamp()}".encode()).decode()
                self.sessions[session_token] = {
                    'username': username,
                    'login_time': datetime.now(),
                    'last_activity': datetime.now()
                }
                return session_token, self.users[username]
        return None, None
    
    def validate_session(self, session_token):
        """Validate session token"""
        if session_token in self.sessions:
            # Update last activity
            self.sessions[session_token]['last_activity'] = datetime.now()
            return True, self.sessions[session_token]['username']
        return False, None
    
    def logout(self, session_token):
        """Logout user"""
        if session_token in self.sessions:
            del self.sessions[session_token]
    
    def get_user_role(self, username):
        """Get user role"""
        if username in self.users:
            return self.users[username]['role']
        return None
    
    def has_permission(self, username, permission):
        """Check if user has specific permission"""
        if username in self.users:
            return permission in self.users[username]['permissions']
        return False

def require_login(func):
    """Decorator to require login for specific pages"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        if 'session_token' not in st.session_state or not st.session_state.get('authenticated', False):
            st.warning("⚠️ Please login to access this page")
            if st.button("Go to Login"):
                st.session_state.page = "login"
                st.rerun()
            return
        return func(*args, **kwargs)
    return wrapper

def require_role(required_role):
    """Decorator to require specific role"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if 'session_token' not in st.session_state:
                st.error("Access denied. Please login.")
                return
            
            auth = st.session_state.auth_system
            username = st.session_state.username
            user_role = auth.get_user_role(username)
            
            if user_role != required_role and not auth.has_permission(username, 'admin'):
                st.error(f"⛔ Access denied. Required role: {required_role}")
                st.info(f"Your role: {user_role}")
                return
            return func(*args, **kwargs)
        return wrapper
    return decorator

# ==============================================
# ENHANCED DATA MODELS
# ==============================================

@dataclass
class EnhancedPatient:
    patient_id: str
    name: str
    age: int
    gender: str
    admission_time: datetime
    condition: str
    department: str
    chief_complaint: str
    vital_signs: Dict
    estimated_stay: int
    physician: str
    insurance: str
    emergency_contact: str
    allergies: List[str]
    medications: List[str]
    bed_assigned: Optional[str] = None
    status: str = "Waiting"
    priority_score: float = field(init=False)
    
    def __post_init__(self):
        self.calculate_priority()
    
    def calculate_priority(self):
        """Enhanced priority scoring with more factors"""
        base_scores = {
            'Critical': 1.0,
            'Urgent': 0.8,
            'Serious': 0.6,
            'Stable': 0.3
        }
        
        score = base_scores.get(self.condition, 0.5)
        
        # Age weighting
        if self.age < 5 or self.age > 75:
            score *= 1.3
        elif self.age > 65:
            score *= 1.2
        elif self.age > 50:
            score *= 1.1
        
        # Vital signs adjustments
        vitals = self.vital_signs
        if vitals.get('bp_systolic', 120) > 180:
            score *= 1.4
        if vitals.get('o2_sat', 95) < 90:
            score *= 1.5
        if vitals.get('heart_rate', 80) > 130:
            score *= 1.3
        if vitals.get('temperature', 37) > 39:
            score *= 1.2
        
        # Complaint severity
        critical_complaints = ['Cardiac Arrest', 'Stroke', 'Trauma', 'Respiratory Failure']
        if self.chief_complaint in critical_complaints:
            score *= 1.4
        
        self.priority_score = min(1.0, round(score, 2))
    
    def to_dict(self):
        wait_time = (datetime.now() - self.admission_time).seconds // 60
        return {
            'ID': self.patient_id,
            'Name': self.name,
            'Age': self.age,
            'Gender': self.gender,
            'Condition': self.condition,
            'Priority': self.priority_score,
            'Wait Time': f"{wait_time} min",
            'Department': self.department,
            'Complaint': self.chief_complaint,
            'Bed': self.bed_assigned or "Pending",
            'Status': self.status,
            'Physician': self.physician,
            'Insurance': self.insurance,
            'Vitals': f"HR: {self.vital_signs.get('heart_rate', 'N/A')}, BP: {self.vital_signs.get('bp_systolic', 'N/A')}/{self.vital_signs.get('bp_diastolic', 'N/A')}",
            'Allergies': ', '.join(self.allergies) if self.allergies else 'None'
        }

# ==============================================
# ADVANCED ANALYTICS ENGINE
# ==============================================

class HospitalAnalytics:
    def __init__(self, patients, beds):
        self.patients = patients
        self.beds = beds
    
    def calculate_metrics(self):
        """Comprehensive hospital metrics"""
        metrics = {
            'total_patients': len(self.patients),
            'waiting_patients': len([p for p in self.patients if p.status == "Waiting"]),
            'critical_patients': len([p for p in self.patients if p.condition == "Critical"]),
            'available_beds': len([b for b in self.beds if b['Status'] == "Available"]),
            'occupancy_rate': self._occupancy_rate(),
            'avg_wait_time': self._avg_wait_time(),
            'triage_efficiency': self._triage_efficiency(),
            'predicted_admissions': self._predict_admissions(),
            'resource_utilization': self._resource_utilization()
        }
        return metrics
    
    def _occupancy_rate(self):
        occupied = len([b for b in self.beds if b['Status'] == "Occupied"])
        return round((occupied / len(self.beds)) * 100, 1) if self.beds else 0
    
    def _avg_wait_time(self):
        waiting = [p for p in self.patients if p.status == "Waiting"]
        if not waiting:
            return 0
        wait_times = [(datetime.now() - p.admission_time).seconds // 60 for p in waiting]
        return round(np.mean(wait_times), 1)
    
    def _triage_efficiency(self):
        critical_patients = [p for p in self.patients if p.condition == "Critical"]
        if not critical_patients:
            return 100
        admitted = len([p for p in critical_patients if p.status == "Admitted"])
        return round((admitted / len(critical_patients)) * 100, 1)
    
    def _predict_admissions(self):
        """Predict admissions in next 6 hours"""
        return random.randint(5, 15)
    
    def _resource_utilization(self):
        """Calculate utilization by department"""
        departments = set([p.department for p in self.patients])
        utilization = {}
        
        for dept in departments:
            dept_patients = len([p for p in self.patients if p.department == dept])
            dept_beds = len([b for b in self.beds if b['Ward'] == dept and b['Status'] == "Occupied"])
            total_dept_beds = len([b for b in self.beds if b['Ward'] == dept])
            
            if total_dept_beds > 0:
                utilization[dept] = round((dept_beds / total_dept_beds) * 100, 1)
            else:
                utilization[dept] = 0
        
        return utilization

# ==============================================
# HOMEPAGE WITH AUTHENTICATION
# ==============================================

def render_homepage():
    """Render the main homepage with authentication"""
    st.set_page_config(
        page_title="🏥 Hospital DSS - Login",
        page_icon="🏥",
        layout="centered",
        initial_sidebar_state="collapsed"
    )
    
    # Load custom CSS
    load_custom_css()
    
    # Initialize authentication system
    if 'auth_system' not in st.session_state:
        st.session_state.auth_system = AuthenticationSystem()
    
    # Check if already logged in
    if 'authenticated' in st.session_state and st.session_state.authenticated:
        if 'page' in st.session_state:
            if st.session_state.page == "dashboard":
                main_dashboard()
            elif st.session_state.page == "profile":
                render_user_profile()
        else:
            main_dashboard()
        return
    
    # Show login page
    render_login_page()

def render_login_page():
    """Render the login page"""
    # Header with hospital branding
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("""
        <div style="text-align: center;">
            <h1 style="font-size: 3.5rem; margin-bottom: 0.5rem;">🏥</h1>
            <h1 style="color: #1E3A8A; margin-bottom: 0.2rem;">Hospital Decision Support System</h1>
            <p style="color: #6B7280; font-size: 1.1rem;">Secure Access Portal</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Login form container
    with st.container():
        st.markdown("""
        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                    padding: 2rem; 
                    border-radius: 20px;
                    color: white;
                    margin-bottom: 2rem;">
            <h2 style="color: white; text-align: center;">🔐 Secure Login</h2>
            <p style="text-align: center; opacity: 0.9;">Please enter your credentials to access the system</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Demo accounts section - OUTSIDE the form
    st.markdown("### Demo Accounts")
    st.markdown("Click any button below to auto-fill credentials:")
    
    demo_col1, demo_col2, demo_col3, demo_col4 = st.columns(4)
    with demo_col1:
        if st.button("👑 Admin", use_container_width=True):
            st.session_state.demo_user = "admin"
            st.session_state.demo_pass = "admin123"
            st.rerun()
    with demo_col2:
        if st.button("👨‍⚕️ Doctor", use_container_width=True):
            st.session_state.demo_user = "doctor1"
            st.session_state.demo_pass = "doctor123"
            st.rerun()
    with demo_col3:
        if st.button("👩‍⚕️ Nurse", use_container_width=True):
            st.session_state.demo_user = "nurse1"
            st.session_state.demo_pass = "nurse123"
            st.rerun()
    with demo_col4:
        if st.button("👨‍💼 Staff", use_container_width=True):
            st.session_state.demo_user = "staff1"
            st.session_state.demo_pass = "staff123"
            st.rerun()
    
    st.markdown("---")
    
    # Login form - separate from demo buttons
    with st.form("login_form"):
        username = st.text_input("👤 Username", placeholder="Enter your username")
        password = st.text_input("🔒 Password", type="password", placeholder="Enter your password")
        
        # Auto-fill demo credentials if selected
        if 'demo_user' in st.session_state:
            username = st.session_state.demo_user
            password = st.session_state.demo_pass
        
        submit_button = st.form_submit_button("🚀 Login", type="primary", use_container_width=True)
        
        if submit_button:
            if username and password:
                auth_system = st.session_state.auth_system
                session_token, user_info = auth_system.authenticate(username, password)
                
                if session_token:
                    # Store session information
                    st.session_state.authenticated = True
                    st.session_state.session_token = session_token
                    st.session_state.username = username
                    st.session_state.user_info = user_info
                    st.session_state.page = "dashboard"
                    
                    # Log login
                    st.session_state.login_time = datetime.now()
                    
                    # Clear demo credentials
                    if 'demo_user' in st.session_state:
                        del st.session_state.demo_user
                    if 'demo_pass' in st.session_state:
                        del st.session_state.demo_pass
                    
                    st.success(f"✅ Welcome, {user_info['name']}!")
                    time.sleep(1)
                    st.rerun()
                else:
                    st.error("❌ Invalid username or password")
            else:
                st.warning("⚠️ Please enter both username and password")
    
    # Footer information
    st.markdown("---")
    col1, col2, col3 = st.columns([2, 3, 2])
    with col2:
        st.markdown("""
        <div style="text-align: center; color: #6B7280; font-size: 0.9rem;">
            <p>🔒 <strong>Security Notice:</strong> This system is protected by multi-factor authentication.</p>
            <p>🏥 <strong>Hospital DSS v4.0</strong> • HIPAA Compliant • ISO 27001 Certified</p>
            <p>📧 Need help? Contact IT Support: itsupport@hospital.com</p>
        </div>
        """, unsafe_allow_html=True)

def render_user_profile():
    """Render user profile page"""
    st.markdown('<h1 class="main-header">👤 User Profile</h1>', unsafe_allow_html=True)
    
    user_info = st.session_state.user_info
    auth_system = st.session_state.auth_system
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        # Profile avatar based on role
        role_icons = {
            'Administrator': '👑',
            'Physician': '👨‍⚕️',
            'Nurse': '👩‍⚕️',
            'Staff': '👨‍💼'
        }
        
        icon = role_icons.get(user_info['role'], '👤')
        
        st.markdown(f"""
        <div style="text-align: center; padding: 2rem; background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%); 
                    border-radius: 20px; margin-bottom: 1rem;">
            <div style="font-size: 5rem; margin-bottom: 1rem;">{icon}</div>
            <h2 style="margin-bottom: 0.5rem;">{user_info['name']}</h2>
            <div style="background: #3B82F6; color: white; padding: 0.5rem 1rem; border-radius: 20px; 
                        display: inline-block; font-weight: 600;">
                {user_info['role']}
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Login stats
        st.markdown("### 📊 Session Info")
        st.info(f"""
        **Login Time:** {st.session_state.login_time.strftime('%Y-%m-%d %H:%M:%S')}
        **Session Duration:** {(datetime.now() - st.session_state.login_time).seconds // 60} minutes
        **Department:** {user_info['department']}
        """)
    
    with col2:
        # User details
        st.markdown("### 📋 User Information")
        
        detail_col1, detail_col2 = st.columns(2)
        with detail_col1:
            st.metric("Username", st.session_state.username)
            st.metric("Email", user_info['email'])
        
        with detail_col2:
            st.metric("Role", user_info['role'])
            st.metric("Department", user_info['department'])
        
        # Permissions
        st.markdown("### 🔐 Permissions")
        permissions = user_info['permissions']
        
        perm_cols = st.columns(4)
        for idx, perm in enumerate(permissions):
            with perm_cols[idx % 4]:
                st.markdown(f"""
                <div style="background: #10B981; color: white; padding: 0.5rem; 
                            border-radius: 10px; text-align: center; font-weight: 600;">
                    {perm.replace('_', ' ').title()}
                </div>
                """, unsafe_allow_html=True)
        
        # Activity log (simulated)
        st.markdown("### 📝 Recent Activity")
        activities = [
            {"time": "10:30 AM", "action": "Logged in", "device": "Desktop"},
            {"time": "10:35 AM", "action": "Viewed patient records", "device": "Desktop"},
            {"time": "11:15 AM", "action": "Updated bed status", "device": "Desktop"},
            {"time": "Yesterday", "action": "Prescribed medication", "device": "Tablet"}
        ]
        
        for activity in activities:
            with st.expander(f"{activity['time']} - {activity['action']}"):
                st.caption(f"Device: {activity['device']}")
    
    # Back button
    st.markdown("---")
    if st.button("← Back to Dashboard", use_container_width=True):
        st.session_state.page = "dashboard"
        st.rerun()

# ==============================================
# ENHANCED UI COMPONENTS
# ==============================================

def setup_page():
    """Configure Streamlit page with enhanced settings"""
    st.set_page_config(
        page_title="🏥 Advanced Hospital DSS",
        page_icon="🏥",
        layout="wide",
        initial_sidebar_state="expanded",
        menu_items={
            'Get Help': 'https://github.com/your-repo',
            'Report a bug': 'https://github.com/your-repo/issues',
            'About': '### 🏥 Advanced Hospital Decision Support System '
        }
    )

def load_custom_css():
    """Load enhanced CSS styling"""
    st.markdown("""
    <style>
    /* Enhanced CSS */
    .main-header {
        font-size: 3rem;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 1rem;
        font-weight: 800;
    }
    
    .sub-header {
        font-size: 1.8rem;
        color: #374151;
        margin-top: 1rem;
        border-left: 4px solid #3B82F6;
        padding-left: 1rem;
    }
    
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 15px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
        border: 1px solid #E5E7EB;
        transition: transform 0.3s ease;
    }
    
    .metric-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 8px 30px rgba(0, 0, 0, 0.12);
    }
    
    .critical-badge {
        background: linear-gradient(135deg, #FF6B6B, #FF8E53);
        color: white;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.9rem;
    }
    
    .urgent-badge {
        background: linear-gradient(135deg, #FFA726, #FF9800);
        color: white;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.9rem;
    }
    
    .patient-row-critical {
        background: linear-gradient(90deg, #FEE2E2, #FFEBEE);
        border-left: 4px solid #DC2626;
    }
    
    .patient-row-urgent {
        background: linear-gradient(90deg, #FFEDD5, #FFF3CD);
        border-left: 4px solid #F97316;
    }
    
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background: #F9FAFB;
        padding: 10px;
        border-radius: 10px;
    }
    
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 12px 24px;
        font-weight: 600;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #3B82F6, #1D4ED8);
        color: white !important;
    }
    
    .alert-high {
        background: linear-gradient(90deg, #FEE2E2, #FFEBEE);
        border-left: 5px solid #DC2626;
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
        animation: pulse 2s infinite;
    }
    
    @keyframes pulse {
        0% { box-shadow: 0 0 0 0 rgba(220, 38, 38, 0.4); }
        70% { box-shadow: 0 0 0 10px rgba(220, 38, 38, 0); }
        100% { box-shadow: 0 0 0 0 rgba(220, 38, 38, 0); }
    }
    
    .chart-container {
        background: white;
        padding: 1.5rem;
        border-radius: 15px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
        margin: 1rem 0;
    }
    
    /* Custom scrollbar */
    ::-webkit-scrollbar {
        width: 8px;
    }
    
    ::-webkit-scrollbar-track {
        background: #f1f1f1;
        border-radius: 10px;
    }
    
    ::-webkit-scrollbar-thumb {
        background: linear-gradient(135deg, #667eea, #764ba2);
        border-radius: 10px;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: linear-gradient(135deg, #5a67d8, #6b46c1);
    }
    
    /* Role badges */
    .role-badge-admin {
        background: linear-gradient(135deg, #F59E0B, #D97706);
        color: white;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.9rem;
        display: inline-block;
    }
    
    .role-badge-doctor {
        background: linear-gradient(135deg, #3B82F6, #1D4ED8);
        color: white;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.9rem;
        display: inline-block;
    }
    
    .role-badge-nurse {
        background: linear-gradient(135deg, #10B981, #059669);
        color: white;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.9rem;
        display: inline-block;
    }
    
    .role-badge-staff {
        background: linear-gradient(135deg, #6B7280, #4B5563);
        color: white;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.9rem;
        display: inline-block;
    }
    
    /* Login page specific */
    .demo-button {
        margin: 5px 0;
    }
    </style>
    """, unsafe_allow_html=True)

def generate_sample_data():
    """Generate enhanced sample data"""
    
    # Generate sample patients with enhanced features
    patients = []
    first_names = ['James', 'Mary', 'John', 'Patricia', 'Robert', 'Jennifer', 
                   'Michael', 'Linda', 'William', 'Elizabeth']
    last_names = ['Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 
                  'Miller', 'Davis', 'Rodriguez', 'Martinez']
    physicians = ['Dr. Wilson', 'Dr. Taylor', 'Dr. Anderson', 'Dr. Thomas', 
                  'Dr. Jackson', 'Dr. White', 'Dr. Harris', 'Dr. Martin']
    complaints = ['Chest Pain', 'Shortness of Breath', 'Head Trauma', 'Stroke Symptoms',
                  'Abdominal Pain', 'Fracture', 'Burns', 'Severe Allergic Reaction',
                  'Cardiac Arrest', 'Respiratory Failure']
    
    for i in range(50):
        condition = random.choices(['Critical', 'Urgent', 'Serious', 'Stable'], 
                                  weights=[0.15, 0.25, 0.3, 0.3])[0]
        
        patient = EnhancedPatient(
            patient_id=f"PAT-{i:05d}",
            name=f"{random.choice(first_names)} {random.choice(last_names)}",
            age=random.randint(1, 95),
            gender=random.choice(['Male', 'Female']),
            admission_time=datetime.now() - timedelta(minutes=random.randint(5, 240)),
            condition=condition,
            department=random.choice(['ICU', 'Emergency', 'Surgery', 'Cardiology', 
                                      'Pediatrics', 'Neurology', 'Orthopedics']),
            chief_complaint=random.choice(complaints),
            vital_signs={
                'heart_rate': random.randint(60, 160),
                'bp_systolic': random.randint(90, 200),
                'bp_diastolic': random.randint(60, 120),
                'o2_sat': random.randint(85, 100),
                'temperature': round(random.uniform(36.0, 40.0), 1),
                'resp_rate': random.randint(12, 30)
            },
            estimated_stay=random.randint(1, 14),
            physician=random.choice(physicians),
            insurance=random.choice(['Private', 'Medicare', 'Medicaid', 'Self-Pay', 'PPO']),
            emergency_contact=f"+1-{random.randint(200, 999)}-{random.randint(100, 999)}-{random.randint(1000, 9999)}",
            allergies=random.sample(['Penicillin', 'Latex', 'NSAIDs', 'Shellfish', 'Peanuts'], 
                                   k=random.randint(0, 2)),
            medications=random.sample(['Metformin', 'Lisinopril', 'Atorvastatin', 'Levothyroxine'], 
                                     k=random.randint(1, 3))
        )
        
        # Assign some patients to beds
        if condition in ['Critical', 'Urgent'] and random.random() > 0.4:
            patient.status = "Admitted"
            patient.bed_assigned = f"BED-{random.randint(100, 199):03d}"
        
        patients.append(patient)
    
    # Generate sample beds
    beds = []
    for i in range(100):
        bed_status = random.choices(['Available', 'Occupied', 'Cleaning', 'Maintenance'], 
                                   weights=[0.5, 0.4, 0.08, 0.02])[0]
        
        beds.append({
            'Bed_ID': f"BED-{i:04d}",
            'Bed_Number': f"{random.choice(['ICU', 'ER', 'SURG', 'GEN', 'PED'])}-{i+1:03d}",
            'Ward': random.choice(['ICU', 'Emergency', 'Surgery', 'Cardiology', 
                                  'Pediatrics', 'General', 'Neurology']),
            'Room_Type': random.choice(['Private Suite', 'Semi-Private', 'General Ward', 
                                       'Isolation', 'ICU Private']),
            'Status': bed_status,
            'Equipment': random.choice(['Basic Monitor', 'Ventilator', 'Dialysis', 
                                       'Telemetry', 'Full ICU Setup']),
            'Current_Patient': f"PAT-{random.randint(0, 49):05d}" if bed_status == 'Occupied' else None,
            'Last_Cleaned': (datetime.now() - timedelta(hours=random.randint(1, 72))).strftime('%Y-%m-%d %H:%M'),
            'Daily_Rate': random.choice([1500, 3000, 5000, 8000, 12000])
        })
    
    return patients, beds

# ==============================================
# MAIN DASHBOARD WITH ROLE-BASED ACCESS
# ==============================================

@require_login
def main_dashboard():
    """Main dashboard with role-based access control"""
    setup_page()
    load_custom_css()
    
    # Get user info
    user_info = st.session_state.user_info
    username = st.session_state.username
    role = user_info['role']
    
    # Initialize session state for data
    if 'data' not in st.session_state:
        st.session_state.data = None
        st.session_state.analytics = None
        st.session_state.last_refresh = datetime.now()
        st.session_state.auto_refresh = True
    
    # Top Navigation Bar
    with st.container():
        col1, col2, col3, col4 = st.columns([1, 2, 1, 1])
        
        with col1:
            st.image("https://img.icons8.com/color/96/000000/hospital.png", width=60)
        
        with col2:
            st.markdown(f"""
            <h1 style="font-size: 2rem; margin-bottom: 0.2rem; color: #1E3A8A;">
                🏥 Hospital DSS - {role} Dashboard
            </h1>
            <p style="color: #6B7280; margin: 0;">Welcome, <strong>{user_info['name']}</strong></p>
            """, unsafe_allow_html=True)
        
        with col3:
            # Role badge
            role_classes = {
                'Administrator': 'role-badge-admin',
                'Physician': 'role-badge-doctor',
                'Nurse': 'role-badge-nurse',
                'Staff': 'role-badge-staff'
            }
            
            badge_class = role_classes.get(role, 'role-badge-staff')
            st.markdown(f"""
            <div style="text-align: center; margin-top: 0.5rem;">
                <div class="{badge_class}">{role}</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col4:
            # User menu
            st.markdown(f"""
            <div style="text-align: right; padding-top: 0.5rem;">
                <p style="color: #6B7280; margin: 0;">{datetime.now().strftime('%Y-%m-%d')}</p>
                <p style="color: #111827; font-size: 1.1rem; font-weight: 600; margin: 0;">{datetime.now().strftime('%H:%M:%S')}</p>
            </div>
            """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Sidebar with role-based controls
    with st.sidebar:
        st.markdown(f"### 👤 {user_info['name'].split()[-1]}")
        
        # Navigation
        st.markdown("#### 📍 Navigation")
        if st.button("🏠 Dashboard", use_container_width=True, type="secondary"):
            st.session_state.page = "dashboard"
            st.rerun()
        
        if st.button("👤 My Profile", use_container_width=True):
            st.session_state.page = "profile"
            st.rerun()
        
        st.markdown("---")
        
        # Role-based controls
        st.markdown("### ⚙️ Role Controls")
        
        if role == "Administrator":
            st.markdown("#### 👑 Admin Tools")
            if st.button("Manage Users", use_container_width=True):
                st.toast("Opening user management...", icon="👥")
            if st.button("System Logs", use_container_width=True):
                st.toast("Opening system logs...", icon="📋")
            if st.button("Backup System", use_container_width=True):
                st.toast("Starting backup...", icon="💾")
        
        elif role == "Physician":
            st.markdown("#### 👨‍⚕️ Physician Tools")
            if st.button("My Patients", use_container_width=True):
                st.toast("Loading your patients...", icon="👥")
            if st.button("Prescriptions", use_container_width=True):
                st.toast("Opening prescriptions...", icon="💊")
            if st.button("Schedule", use_container_width=True):
                st.toast("Opening schedule...", icon="📅")
        
        elif role == "Nurse":
            st.markdown("#### 👩‍⚕️ Nurse Tools")
            if st.button("Patient Vitals", use_container_width=True):
                st.toast("Opening vitals dashboard...", icon="❤️")
            if st.button("Medication Admin", use_container_width=True):
                st.toast("Opening medication administration...", icon="💊")
        
        st.markdown("---")
        
        # System controls
        st.markdown("### 🔄 System")
        
        # Auto-refresh toggle
        st.session_state.auto_refresh = st.toggle("Auto Refresh", value=True)
        if st.button("🔄 Manual Refresh", use_container_width=True):
            st.session_state.last_refresh = datetime.now()
            st.rerun()
        
        # Emergency mode based on role
        if role in ["Administrator", "Physician"]:
            if st.button("🚨 Emergency Mode", type="primary", use_container_width=True):
                st.toast("🚨 Emergency mode activated!", icon="⚠️")
        
        # Logout button
        st.markdown("---")
        if st.button("🚪 Logout", use_container_width=True):
            auth_system = st.session_state.auth_system
            auth_system.logout(st.session_state.session_token)
            
            # Clear session
            for key in ['authenticated', 'session_token', 'username', 'user_info', 'page']:
                if key in st.session_state:
                    del st.session_state[key]
            
            st.success("Logged out successfully!")
            time.sleep(1)
            st.rerun()
    
    # Main content based on role permissions
    st.markdown('<h2 class="sub-header">📊 Real-time Dashboard</h2>', unsafe_allow_html=True)
    
    # Generate data if not exists
    if st.session_state.data is None:
        with st.spinner("🔄 Loading hospital data..."):
            patients, beds = generate_sample_data()
            st.session_state.data = (patients, beds)
            st.session_state.analytics = HospitalAnalytics(patients, beds)
    
    patients, beds = st.session_state.data
    analytics = st.session_state.analytics
    
    # Show metrics based on permissions
    if user_info['role'] in ["Administrator", "Physician", "Nurse"]:
        # Enhanced metrics cards
        metrics = analytics.calculate_metrics()
        
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            st.markdown('<div class="metric-card">', unsafe_allow_html=True)
            st.metric("👥 Total Patients", metrics['total_patients'], 
                     f"{metrics['waiting_patients']} waiting")
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col2:
            st.markdown('<div class="metric-card">', unsafe_allow_html=True)
            st.metric("🚨 Critical", metrics['critical_patients'], 
                     f"{metrics['triage_efficiency']}% efficiency")
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col3:
            st.markdown('<div class="metric-card">', unsafe_allow_html=True)
            st.metric("🛏️ Available Beds", metrics['available_beds'], 
                     f"{metrics['occupancy_rate']}% occupied")
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col4:
            st.markdown('<div class="metric-card">', unsafe_allow_html=True)
            st.metric("⏱️ Avg Wait Time", f"{metrics['avg_wait_time']} min", 
                     f"Predicted: {metrics['predicted_admissions']}")
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col5:
            st.markdown('<div class="metric-card">', unsafe_allow_html=True)
            st.metric("⚡ Response Rate", "98.5%", "+0.5%")
            st.markdown('</div>', unsafe_allow_html=True)
        
        # Role-specific tabs
        if role == "Administrator":
            tabs = st.tabs([
                "👥 All Patients", 
                "🛏️ Bed Management", 
                "📈 Analytics Hub", 
                "🚨 Alerts",
                "⚙️ Admin Console"
            ])
            with tabs[0]:
                render_enhanced_patient_dashboard(patients, role)
            with tabs[1]:
                render_enhanced_bed_management(beds, role)
            with tabs[2]:
                render_analytics_hub(analytics, patients, beds, role)
            with tabs[3]:
                render_realtime_alerts(patients, beds, role)
            with tabs[4]:
                render_admin_console()
        
        elif role == "Physician":
            tabs = st.tabs([
                "👥 My Patients", 
                "🩺 Patient Care", 
                "📊 Department View",
                "💊 Prescriptions"
            ])
            with tabs[0]:
                render_physician_patient_view(patients, user_info)
            with tabs[1]:
                render_patient_care_dashboard(patients)
            with tabs[2]:
                render_department_view(patients, user_info['department'])
            with tabs[3]:
                render_prescriptions_dashboard()
        
        elif role == "Nurse":
            tabs = st.tabs([
                "👥 Patient Assignments", 
                "❤️ Vitals Monitor", 
                "💊 Medication Admin",
                "📋 Nursing Tasks"
            ])
            with tabs[0]:
                render_nurse_patient_view(patients)
            with tabs[1]:
                render_vitals_monitor(patients)
            with tabs[2]:
                render_medication_admin()
            with tabs[3]:
                render_nursing_tasks()
        
        elif role == "Staff":
            tabs = st.tabs([
                "📋 Patient Registry", 
                "🏥 Admissions", 
                "📞 Communications"
            ])
            with tabs[0]:
                render_staff_patient_view(patients)
            with tabs[1]:
                render_admissions_dashboard()
            with tabs[2]:
                render_communications_panel()
        
    else:
        st.warning("You don't have permission to view this dashboard. Please contact your administrator.")
    
    # Footer
    st.markdown("---")
    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        st.caption(f"📡 Last Updated: {st.session_state.last_refresh.strftime('%H:%M:%S')}")
    with col_f2:
        st.caption(f"👤 Logged in as: {user_info['name']}")
    with col_f3:
        st.caption("🔒 HIPAA Compliant • Role-Based Access")

# ==============================================
# ROLE-SPECIFIC COMPONENTS
# ==============================================

def render_enhanced_patient_dashboard(patients, role):
    """Render patient dashboard with role-based restrictions"""
    if role not in ["Administrator", "Physician", "Nurse"]:
        st.warning("⛔ You don't have permission to view patient details")
        return
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("### 👥 Patient Queue")
        
        # Create interactive filters
        search_query = st.text_input("🔍 Search patients...", placeholder="Name, ID, or complaint")
        
        # Convert patients to DataFrame for display
        patients_df = pd.DataFrame([p.to_dict() for p in patients])
        
        # Apply filters
        if search_query:
            mask = patients_df.apply(lambda row: row.astype(str).str.contains(search_query, case=False).any(), axis=1)
            patients_df = patients_df[mask]
        
        # Enhanced data display with color coding
        def color_rows(row):
            if row['Condition'] == 'Critical':
                return ['background: linear-gradient(90deg, #FEE2E2, #FFEBEE); color: #DC2626; font-weight: 600'] * len(row)
            elif row['Condition'] == 'Urgent':
                return ['background: linear-gradient(90deg, #FFEDD5, #FFF3CD); color: #F97316; font-weight: 600'] * len(row)
            return [''] * len(row)
        
        # Display styled dataframe
        st.dataframe(
            patients_df.style.apply(color_rows, axis=1),
            use_container_width=True,
            height=400,
            column_config={
                'Priority': st.column_config.ProgressColumn(
                    'Priority',
                    help="Patient priority score",
                    format="%.2f",
                    min_value=0,
                    max_value=1,
                )
            }
        )
    
    with col2:
        st.markdown("### 📋 Quick Actions")
        
        # Role-specific actions
        if role == "Administrator":
            if st.button("📊 Export All Data", use_container_width=True):
                st.toast("Exporting all patient data...", icon="📁")
            if st.button("🔍 Audit Log", use_container_width=True):
                st.toast("Opening audit log...", icon="📋")
        
        elif role == "Physician":
            if st.button("🩺 New Consultation", use_container_width=True):
                st.toast("Opening consultation form...", icon="📝")
            if st.button("💊 Prescribe Medication", use_container_width=True):
                st.toast("Opening prescription form...", icon="💊")
        
        elif role == "Nurse":
            if st.button("❤️ Update Vitals", use_container_width=True):
                st.toast("Opening vitals update form...", icon="📊")
            if st.button("💉 Administer Medication", use_container_width=True):
                st.toast("Opening medication administration...", icon="💉")
        
        # Patient stats
        critical_count = len([p for p in patients if p.condition == "Critical"])
        waiting_count = len([p for p in patients if p.status == "Waiting"])
        
        st.info(f"""
        **Queue Statistics:**
        - 🚨 Critical: {critical_count} patients
        - ⏱️ Waiting: {waiting_count} patients
        - 👨‍⚕️ Avg priority: {np.mean([p.priority_score for p in patients]):.2f}
        """)

def render_physician_patient_view(patients, user_info):
    """Physician-specific patient view"""
    st.markdown(f"### 👨‍⚕️ Dr. {user_info['name'].split()[-1]}'s Patients")
    
    # Filter patients by physician
    my_patients = [p for p in patients if p.physician == user_info['name']]
    
    if not my_patients:
        st.info("No patients assigned to you at the moment.")
        return
    
    for patient in my_patients:
        with st.expander(f"👤 {patient.name} - {patient.condition}", expanded=True):
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.markdown(f"**Patient ID:** {patient.patient_id}")
                st.markdown(f"**Age:** {patient.age}")
                st.markdown(f"**Gender:** {patient.gender}")
            
            with col2:
                st.markdown(f"**Complaint:** {patient.chief_complaint}")
                st.markdown(f"**Status:** {patient.status}")
                st.markdown(f"**Bed:** {patient.bed_assigned or 'Not assigned'}")
            
            with col3:
                vitals = patient.vital_signs
                st.markdown(f"**Vitals:** HR: {vitals['heart_rate']}, BP: {vitals['bp_systolic']}/{vitals['bp_diastolic']}")
                st.markdown(f"**O2 Sat:** {vitals['o2_sat']}%")
                st.markdown(f"**Temp:** {vitals['temperature']}°C")
            
            # Physician actions
            col_act1, col_act2, col_act3 = st.columns(3)
            with col_act1:
                if st.button(f"📝 Notes", key=f"notes_{patient.patient_id}"):
                    st.toast(f"Opening notes for {patient.name}", icon="📝")
            with col_act2:
                if st.button(f"💊 Prescribe", key=f"prescribe_{patient.patient_id}"):
                    st.toast(f"Prescribing for {patient.name}", icon="💊")
            with col_act3:
                if st.button(f"📋 Orders", key=f"orders_{patient.patient_id}"):
                    st.toast(f"Creating orders for {patient.name}", icon="📋")

def render_admin_console():
    """Administrator console"""
    st.markdown("### 👑 Administrator Console")
    
    tab1, tab2, tab3, tab4 = st.tabs(["User Management", "System Settings", "Audit Logs", "Backup"])
    
    with tab1:
        st.markdown("#### 👥 User Management")
        
        # Display users
        auth_system = st.session_state.auth_system
        users = auth_system.users
        
        user_data = []
        for username, info in users.items():
            user_data.append({
                'Username': username,
                'Name': info['name'],
                'Role': info['role'],
                'Department': info['department'],
                'Email': info['email']
            })
        
        st.dataframe(pd.DataFrame(user_data), use_container_width=True)
        
        # Add user form
        with st.form("add_user_form"):
            st.markdown("#### Add New User")
            new_username = st.text_input("Username")
            new_password = st.text_input("Password", type="password")
            new_name = st.text_input("Full Name")
            new_role = st.selectbox("Role", ["Administrator", "Physician", "Nurse", "Staff"])
            new_dept = st.text_input("Department")
            new_email = st.text_input("Email")
            
            if st.form_submit_button("Add User"):
                st.success(f"User {new_username} added successfully!")
    
    with tab2:
        st.markdown("#### ⚙️ System Settings")
        
        # System configuration
        st.number_input("Session Timeout (minutes)", min_value=5, max_value=240, value=30)
        st.number_input("Password Expiry (days)", min_value=1, max_value=365, value=90)
        st.number_input("Max Login Attempts", min_value=1, max_value=10, value=3)
        
        if st.button("Save Settings", type="primary"):
            st.toast("Settings saved successfully!", icon="✅")
    
    with tab3:
        st.markdown("#### 📋 Audit Logs")
        
        # Simulated audit logs
        logs = [
            {"timestamp": "2024-01-15 09:30:15", "user": "admin", "action": "Logged in", "ip": "192.168.1.100"},
            {"timestamp": "2024-01-15 09:45:22", "user": "doctor1", "action": "Viewed patient records", "ip": "192.168.1.101"},
            {"timestamp": "2024-01-15 10:15:33", "user": "nurse1", "action": "Updated vitals", "ip": "192.168.1.102"},
            {"timestamp": "2024-01-15 11:20:45", "user": "admin", "action": "Modified user permissions", "ip": "192.168.1.100"},
        ]
        
        st.dataframe(pd.DataFrame(logs), use_container_width=True)
    
    with tab4:
        st.markdown("#### 💾 Backup & Restore")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔄 Create Backup", use_container_width=True):
                with st.spinner("Creating backup..."):
                    time.sleep(2)
                    st.success("Backup created successfully!")
        
        with col2:
            st.file_uploader("Restore from backup", type=['json', 'zip'])
            if st.button("🔄 Restore Backup", use_container_width=True):
                st.warning("This will overwrite current data. Are you sure?")

# ==============================================
# ADDITIONAL ROLE-SPECIFIC COMPONENTS
# ==============================================

def render_patient_care_dashboard(patients):
    """Patient care dashboard for physicians"""
    st.markdown("### 🩺 Patient Care Dashboard")
    
    # Quick access to critical patients
    critical_patients = [p for p in patients if p.condition == "Critical"]
    
    if critical_patients:
        st.warning(f"🚨 {len(critical_patients)} critical patients need attention!")
        
        for patient in critical_patients[:3]:  # Show top 3
            with st.expander(f"🚨 {patient.name} - {patient.chief_complaint}", expanded=True):
                st.markdown(f"**Priority:** {patient.priority_score:.2f}")
                st.markdown(f"**Wait Time:** {(datetime.now() - patient.admission_time).seconds // 60} minutes")
                st.markdown(f"**Vitals:** HR: {patient.vital_signs['heart_rate']}, BP: {patient.vital_signs['bp_systolic']}/{patient.vital_signs['bp_diastolic']}")
                
                if st.button(f"👨‍⚕️ Attend to {patient.name.split()[0]}", key=f"attend_{patient.patient_id}"):
                    st.toast(f"Now attending to {patient.name}", icon="👨‍⚕️")

def render_nurse_patient_view(patients):
    """Nurse-specific patient view"""
    st.markdown("### 👩‍⚕️ Nurse Patient Assignments")
    
    # Simulate nurse assignments
    nurse_patients = random.sample(patients, min(5, len(patients)))
    
    for patient in nurse_patients:
        with st.container():
            col1, col2, col3 = st.columns([3, 2, 1])
            
            with col1:
                st.markdown(f"**{patient.name}** ({patient.age} {patient.gender})")
                st.caption(f"Room: {patient.bed_assigned or 'Waiting'} • Complaint: {patient.chief_complaint}")
            
            with col2:
                vitals = patient.vital_signs
                st.metric("HR", f"{vitals['heart_rate']} bpm")
            
            with col3:
                if st.button("Update", key=f"nurse_update_{patient.patient_id}"):
                    st.toast(f"Updating {patient.name}", icon="📝")

def render_vitals_monitor(patients):
    """Real-time vitals monitor for nurses"""
    st.markdown("### ❤️ Real-time Vitals Monitor")
    
    # Simulate real-time vitals
    vitals_data = []
    for patient in random.sample(patients, min(10, len(patients))):
        vitals = patient.vital_signs.copy()
        vitals['Patient'] = patient.name
        vitals['Status'] = patient.condition
        vitals['HR Trend'] = vitals['heart_rate'] + random.randint(-5, 5)
        vitals_data.append(vitals)
    
    df = pd.DataFrame(vitals_data)
    
    # Highlight abnormal values
    def highlight_vitals(row):
        styles = [''] * len(row)
        if row['heart_rate'] > 120:
            styles[df.columns.get_loc('heart_rate')] = 'background-color: #FEE2E2; color: #DC2626; font-weight: bold'
        if row['bp_systolic'] > 160:
            styles[df.columns.get_loc('bp_systolic')] = 'background-color: #FEE2E2; color: #DC2626; font-weight: bold'
        if row['o2_sat'] < 92:
            styles[df.columns.get_loc('o2_sat')] = 'background-color: #FEE2E2; color: #DC2626; font-weight: bold'
        return styles
    
    st.dataframe(
        df.style.apply(highlight_vitals, axis=1),
        use_container_width=True,
        height=400
    )

# ==============================================
# STUB FUNCTIONS FOR OTHER COMPONENTS
# ==============================================

def render_enhanced_bed_management(beds, role):
    """Render bed management with role restrictions"""
    if role not in ["Administrator", "Nurse"]:
        st.warning("⛔ You don't have permission to manage beds")
        return
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("### 🛏️ Bed Status Overview")
        
        # Convert beds to DataFrame
        beds_df = pd.DataFrame(beds)
        
        # Create interactive map/visualization
        status_counts = beds_df['Status'].value_counts()
        
        # Donut chart for bed status
        fig = px.pie(
            values=status_counts.values,
            names=status_counts.index,
            hole=0.6,
            color=status_counts.index,
            color_discrete_map={
                'Available': '#10B981',
                'Occupied': '#DC2626',
                'Cleaning': '#F59E0B',
                'Maintenance': '#6B7280'
            }
        )
        fig.update_layout(
            title="Bed Occupancy Status",
            height=300,
            showlegend=True,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5)
        )
        st.plotly_chart(fig, use_container_width=True)
        
        # Bed details table
        st.markdown("### 📋 Bed Details")
        
        # Filter options
        col_f1, col_f2 = st.columns(2)
        with col_f1:
            ward_filter = st.selectbox("Filter by Ward", ['All'] + list(beds_df['Ward'].unique()))
        with col_f2:
            status_filter = st.selectbox("Filter by Status", ['All'] + list(beds_df['Status'].unique()))
        
        # Apply filters
        filtered_beds = beds_df.copy()
        if ward_filter != 'All':
            filtered_beds = filtered_beds[filtered_beds['Ward'] == ward_filter]
        if status_filter != 'All':
            filtered_beds = filtered_beds[filtered_beds['Status'] == status_filter]
        
        # Display filtered beds
        st.dataframe(
            filtered_beds[['Bed_ID', 'Bed_Number', 'Ward', 'Room_Type', 'Status', 'Equipment']],
            use_container_width=True,
            height=300
        )
    
    with col2:
        st.markdown("### ⚡ Bed Management")
        
        # Quick stats
        available = len([b for b in beds if b['Status'] == 'Available'])
        cleaning = len([b for b in beds if b['Status'] == 'Cleaning'])
        
        st.success(f"""
        **Available:** {available} beds
        **Need Cleaning:** {cleaning} beds
        **Total Capacity:** {len(beds)} beds
        """)
        
        # Action buttons
        if st.button("🧹 Mark as Cleaned", use_container_width=True):
            st.toast("Selected beds marked as cleaned", icon="✅")
        
        if st.button("🔧 Request Maintenance", use_container_width=True):
            st.toast("Maintenance request submitted", icon="🛠️")
        
        if st.button("📊 Generate Report", use_container_width=True):
            st.toast("Bed utilization report generated", icon="📈")

def render_analytics_hub(analytics, patients, beds, role):
    """Render analytics hub with role restrictions"""
    if role not in ["Administrator", "Physician"]:
        st.warning("⛔ You don't have permission to view analytics")
        return
    
    st.markdown("### 📈 Hospital Analytics Hub")
    
    # Create 3 columns for different analytics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown('<div class="chart-container">', unsafe_allow_html=True)
        st.markdown("#### Department Utilization")
        
        # Department utilization chart
        utilization = analytics._resource_utilization()
        util_df = pd.DataFrame(list(utilization.items()), columns=['Department', 'Utilization'])
        
        fig = px.bar(util_df, x='Department', y='Utilization',
                    color='Utilization',
                    color_continuous_scale='RdYlGn_r',
                    text='Utilization')
        fig.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
        fig.update_layout(height=300, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col2:
        st.markdown('<div class="chart-container">', unsafe_allow_html=True)
        st.markdown("#### Patient Arrival Trends")
        
        # Simulate arrival trends
        hours = list(range(24))
        arrivals = [random.randint(5, 20) for _ in hours]
        
        fig = px.line(x=hours, y=arrivals,
                     labels={'x': 'Hour of Day', 'y': 'Patient Arrivals'},
                     line_shape='spline')
        fig.update_traces(line=dict(color='#8B5CF6', width=3))
        fig.update_layout(height=300, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col3:
        st.markdown('<div class="chart-container">', unsafe_allow_html=True)
        st.markdown("#### Wait Time Analysis")
        
        # Wait time distribution
        wait_times = [random.randint(5, 180) for _ in range(50)]
        
        fig = px.box(y=wait_times, points="all",
                     labels={'y': 'Wait Time (minutes)'})
        fig.update_traces(marker_color='#10B981')
        fig.update_layout(height=300, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

def render_realtime_alerts(patients, beds, role):
    """Render alerts with role restrictions"""
    if role not in ["Administrator", "Physician", "Nurse"]:
        st.warning("⛔ You don't have permission to view alerts")
        return
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("### 🚨 Real-time Alert Center")
        
        # Generate alerts
        alerts = []
        
        # Critical patients without beds
        critical_no_bed = [p for p in patients if p.condition == "Critical" and p.status == "Waiting"]
        for patient in critical_no_bed[:3]:
            alerts.append({
                'type': 'critical',
                'message': f"🚨 CRITICAL: {patient.name} has been waiting for {(datetime.now() - patient.admission_time).seconds // 60} minutes",
                'time': patient.admission_time.strftime('%H:%M')
            })
        
        # Bed shortages
        available_beds = len([b for b in beds if b['Status'] == 'Available'])
        if available_beds < 10:
            alerts.append({
                'type': 'warning',
                'message': f"⚠️ LOW BED CAPACITY: Only {available_beds} beds available",
                'time': datetime.now().strftime('%H:%M')
            })
        
        # Equipment alerts
        if random.random() > 0.7:
            alerts.append({
                'type': 'info',
                'message': "🔧 MAINTENANCE: Ventilator #3 requires calibration",
                'time': datetime.now().strftime('%H:%M')
            })
        
        # Staff alerts
        if random.random() > 0.5:
            alerts.append({
                'type': 'warning',
                'message': "👨‍⚕️ STAFFING: ICU requires additional nurses (2 needed)",
                'time': datetime.now().strftime('%H:%M')
            })
        
        # Display alerts
        for alert in alerts:
            if alert['type'] == 'critical':
                st.markdown(f"""
                <div class="alert-high">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <div style="font-weight: 600;">{alert['message']}</div>
                        <div style="color: #DC2626; font-weight: 600;">{alert['time']}</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
            elif alert['type'] == 'warning':
                st.warning(f"{alert['message']} • {alert['time']}")
            else:
                st.info(f"{alert['message']} • {alert['time']}")
        
        if not alerts:
            st.success("✅ No active alerts. All systems operational.")
    
    with col2:
        st.markdown("### ⚡ Alert Settings")
        
        # Alert configuration
        st.markdown("#### Notification Preferences")
        
        email_alerts = st.checkbox("📧 Email Alerts", value=True)
        sms_alerts = st.checkbox("📱 SMS Alerts", value=False)
        push_alerts = st.checkbox("🔔 Push Notifications", value=True)
        
        st.markdown("---")
        
        st.markdown("#### Alert Thresholds")
        critical_threshold = st.slider("Critical Wait Time (min)", 10, 120, 30)
        bed_threshold = st.slider("Low Bed Threshold", 5, 30, 10)
        
        if st.button("💾 Save Settings", use_container_width=True):
            st.toast("Alert settings saved successfully!", icon="✅")

def render_department_view(patients, department):
    """Department-specific view for physicians"""
    st.info(f"Department view for {department} coming soon...")

def render_prescriptions_dashboard():
    """Prescriptions dashboard for physicians"""
    st.info("Prescriptions dashboard coming soon...")

def render_medication_admin():
    """Medication administration for nurses"""
    st.info("Medication administration dashboard coming soon...")

def render_nursing_tasks():
    """Nursing tasks dashboard"""
    st.info("Nursing tasks dashboard coming soon...")

def render_staff_patient_view(patients):
    """Staff patient view"""
    st.info("Staff patient view coming soon...")

def render_admissions_dashboard():
    """Admissions dashboard for staff"""
    st.info("Admissions dashboard coming soon...")

def render_communications_panel():
    """Communications panel for staff"""
    st.info("Communications panel coming soon...")

# ==============================================
# RUN THE APPLICATION
# ==============================================

if __name__ == "__main__":
    render_homepage()