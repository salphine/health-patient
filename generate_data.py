import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta

def generate_realistic_data():
    """Generate realistic hospital data"""
    
    # Generate patients
    first_names = ['James', 'Mary', 'John', 'Patricia', 'Robert', 'Jennifer']
    last_names = ['Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia']
    
    patients = []
    for i in range(100):
        condition = random.choices(
            ['Critical', 'Urgent', 'Serious', 'Stable'],
            weights=[0.1, 0.2, 0.3, 0.4]
        )[0]
        
        patients.append({
            'Patient_ID': f'PAT-{i:05d}',
            'First_Name': random.choice(first_names),
            'Last_Name': random.choice(last_names),
            'Age': random.randint(1, 95),
            'Gender': random.choice(['Male', 'Female']),
            'Condition': condition,
            'Admission_Time': (datetime.now() - timedelta(minutes=random.randint(0, 240))).strftime('%Y-%m-%d %H:%M'),
            'Department': random.choice(['ICU', 'Emergency', 'Surgery', 'Cardiology']),
            'Priority_Score': round(random.uniform(0.3, 1.0), 2),
            'Status': random.choices(['Waiting', 'Admitted', 'Discharged'], weights=[0.3, 0.5, 0.2])[0],
            'Bed_Assigned': f'BED-{random.randint(100, 200)}' if random.random() > 0.4 else None,
            'Physician': random.choice(['Dr. Wilson', 'Dr. Taylor', 'Dr. Anderson'])
        })
    
    # Generate beds
    beds = []
    for i in range(50):
        beds.append({
            'Bed_ID': f'BED-{i:04d}',
            'Bed_Number': f'{random.choice(["ICU", "ER", "GEN"])}-{i+1:03d}',
            'Ward': random.choice(['ICU', 'Emergency', 'General', 'Surgery']),
            'Status': random.choices(['Available', 'Occupied', 'Cleaning'], weights=[0.5, 0.4, 0.1])[0],
            'Room_Type': random.choice(['Private', 'Semi-Private', 'General']),
            'Equipment': random.choice(['Basic', 'Monitor', 'Ventilator', 'ICU Setup']),
            'Daily_Rate': random.choice([1500, 3000, 5000])
        })
    
    # Save to CSV
    pd.DataFrame(patients).to_csv('data/patients.csv', index=False)
    pd.DataFrame(beds).to_csv('data/beds.csv', index=False)
    
    print(f"✅ Generated {len(patients)} patients and {len(beds)} beds")
    print("📁 Data saved to data/patients.csv and data/beds.csv")

if __name__ == "__main__":
    generate_realistic_data()