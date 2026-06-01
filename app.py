from flask import Flask, render_template, request, redirect, url_for, session, flash
from Data.db_config import get_db_connection, init_db
import os

# Configure app to use root folder for templates and 'Storage/static' for static files
app = Flask(__name__, template_folder='.', static_folder='Storage/static')
app.secret_key = 'rural_healthcare_secure_key'

# Initialize database on startup
init_db()

@app.route('/')
def index():
    return render_template('Storage/templets/index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password)).fetchone()
        conn.close()
        
        if user:
            session['user_id'] = user['id']
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials. Try admin / admin123')
    return render_template('banner/login.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('index'))

# --- DASHBOARD ROUTE ---
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    
    # 1. Get total number of patients
    total_patients_row = conn.execute('SELECT COUNT(*) FROM patients').fetchone()
    total_patients = total_patients_row[0] if total_patients_row else 0
    
    # 2. Find medicines running low (quantity less than 20)
    low_stock = conn.execute('SELECT * FROM inventory WHERE quantity < 20').fetchall()
    
    conn.close()
    
    return render_template('banner/dashboard.html', total_patients=total_patients, low_stock=low_stock)

@app.route('/add_patient', methods=['GET', 'POST'])
def add_patient():
    if 'user_id' not in session: return redirect(url_for('login'))
    if request.method == 'POST':
        name = request.form['name']
        age = request.form['age']
        gender = request.form['gender']
        contact = request.form['contact']
        symptoms = request.form['symptoms']
        
        conn = get_db_connection()
        conn.execute('INSERT INTO patients (name, age, gender, contact, symptoms) VALUES (?, ?, ?, ?, ?)',
                     (name, age, gender, contact, symptoms))
        conn.commit()
        conn.close()
        flash('Patient added successfully!')
        return redirect(url_for('view_patients'))
    return render_template('visualizations/add_patients.html')

@app.route('/view_patients')
def view_patients():
    if 'user_id' not in session: return redirect(url_for('login'))
    conn = get_db_connection()
    patients = conn.execute('SELECT * FROM patients ORDER BY date_recorded DESC').fetchall()
    conn.close()
    return render_template('visualizations/view_patients.html', patients=patients)

@app.route('/search', methods=['GET', 'POST'])
def search():
    if 'user_id' not in session: return redirect(url_for('login'))
    results = []
    if request.method == 'POST':
        query = request.form['query']
        conn = get_db_connection()
        results = conn.execute("SELECT * FROM patients WHERE name LIKE ? OR contact LIKE ?", ('%'+query+'%', '%'+query+'%')).fetchall()
        conn.close()
    return render_template('visualizations/search.html', results=results)

@app.route('/inventory', methods=['GET', 'POST'])
def inventory():
    if 'user_id' not in session: return redirect(url_for('login'))
    conn = get_db_connection()
    if request.method == 'POST':
        med_name = request.form['medicine_name']
        qty = request.form['quantity']
        exp = request.form['expiry_date']
        conn.execute('INSERT INTO inventory (medicine_name, quantity, expiry_date) VALUES (?, ?, ?)', (med_name, qty, exp))
        conn.commit()
    
    items = conn.execute('SELECT * FROM inventory ORDER BY expiry_date ASC').fetchall()
    conn.close()
    return render_template('visualizations/inventory.html', items=items)

# --- EDIT ROUTE ---
@app.route('/edit_patient/<int:id>', methods=['GET', 'POST'])
def edit_patient(id):
    if 'user_id' not in session: return redirect(url_for('login'))
    
    conn = get_db_connection()
    patient = conn.execute('SELECT * FROM patients WHERE id = ?', (id,)).fetchone()
    
    if request.method == 'POST':
        name = request.form['name']
        age = request.form['age']
        gender = request.form['gender']
        contact = request.form['contact']
        symptoms = request.form['symptoms']
        
        conn.execute('''UPDATE patients 
                        SET name = ?, age = ?, gender = ?, contact = ?, symptoms = ?
                        WHERE id = ?''', 
                     (name, age, gender, contact, symptoms, id))
        conn.commit()
        conn.close()
        flash('Patient record updated successfully!')
        return redirect(url_for('view_patients'))
        
    conn.close()
    return render_template('visualizations/edit_patient.html', patient=patient)

# --- DELETE ROUTE ---
@app.route('/delete_patient/<int:id>')
def delete_patient(id):
    if 'user_id' not in session: return redirect(url_for('login'))
    
    conn = get_db_connection()
    conn.execute('DELETE FROM patients WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    
    flash('Patient record deleted successfully!')
    return redirect(url_for('view_patients'))

# --- INVENTORY EDIT ROUTE ---
@app.route('/edit_inventory/<int:id>', methods=['GET', 'POST'])
def edit_inventory(id):
    if 'user_id' not in session: return redirect(url_for('login'))
    
    conn = get_db_connection()
    item = conn.execute('SELECT * FROM inventory WHERE id = ?', (id,)).fetchone()
    
    if request.method == 'POST':
        med_name = request.form['medicine_name']
        qty = request.form['quantity']
        exp = request.form['expiry_date']
        
        conn.execute('''UPDATE inventory 
                        SET medicine_name = ?, quantity = ?, expiry_date = ?
                        WHERE id = ?''', 
                     (med_name, qty, exp, id))
        conn.commit()
        conn.close()
        flash('Inventory updated successfully!')
        return redirect(url_for('inventory'))
        
    conn.close()
    return render_template('visualizations/edit_inventory.html', item=item)

# --- INVENTORY DELETE ROUTE ---
@app.route('/delete_inventory/<int:id>')
def delete_inventory(id):
    if 'user_id' not in session: return redirect(url_for('login'))
    
    conn = get_db_connection()
    conn.execute('DELETE FROM inventory WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    
    flash('Inventory item deleted successfully!')
    return redirect(url_for('inventory'))

# ==========================================
# --- APPOINTMENTS FEATURE ROUTES ---
# ==========================================

@app.route('/appointments')
def appointments():
    if 'user_id' not in session: return redirect(url_for('login'))
    
    conn = get_db_connection()
    # Updated table creation to include 'doctor_name'
    conn.execute('''CREATE TABLE IF NOT EXISTS appointments (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        patient_name TEXT NOT NULL,
                        doctor_name TEXT,
                        appointment_date TEXT NOT NULL,
                        appointment_time TEXT NOT NULL,
                        reason TEXT,
                        status TEXT DEFAULT 'Scheduled'
                    )''')
    
    # Quick fix: In case the table already existed without 'doctor_name', add it.
    try:
        conn.execute("ALTER TABLE appointments ADD COLUMN doctor_name TEXT")
    except:
        pass # The column already exists, which is fine!
        
    conn.commit()
    
    appointments_list = conn.execute('SELECT * FROM appointments ORDER BY appointment_date ASC, appointment_time ASC').fetchall()
    conn.close()
    
    return render_template('visualizations/appointments.html', appointments=appointments_list)

@app.route('/book_appointment', methods=['GET', 'POST'])
def book_appointment():
    if 'user_id' not in session: return redirect(url_for('login'))
    
    if request.method == 'POST':
        patient_name = request.form['patient_name']
        doctor_name = request.form.get('doctor_name', 'Unassigned') # Captured from HTML Dropdown!
        app_date = request.form['appointment_date']
        app_time = request.form['appointment_time']
        reason = request.form['reason']
        
        conn = get_db_connection()
        conn.execute('INSERT INTO appointments (patient_name, doctor_name, appointment_date, appointment_time, reason) VALUES (?, ?, ?, ?, ?)',
                     (patient_name, doctor_name, app_date, app_time, reason))
        conn.commit()
        conn.close()
        
        flash('Appointment booked successfully!')
        return redirect(url_for('appointments'))
        
    return render_template('visualizations/book_appointment.html')


# --- CANCEL APPOINTMENT ROUTE ---
@app.route('/cancel_appointment/<int:id>', methods=['POST'])
def cancel_appointment(id):
    if 'user_id' not in session: return redirect(url_for('login'))
    
    # We use your get_db_connection() here instead of the raw sqlite3 path!
    conn = get_db_connection()
    conn.execute('DELETE FROM appointments WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    
    flash('Appointment canceled successfully!')
    return redirect(url_for('appointments'))

if __name__ == '__main__':
    app.run(debug=True)