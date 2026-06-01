from flask import Blueprint, render_template, request, redirect, url_for, flash
import os
import io
import base64
import pandas as pd
import numpy as np

# Safe backend config for Matplotlib server use
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

analytics_bp = Blueprint('analytics', __name__, template_folder='../../templates')

UPLOADS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'uploads'))

def ensure_uploads_dir():
    """Ensures the uploads folder exists."""
    if not os.path.exists(UPLOADS_DIR):
        os.makedirs(UPLOADS_DIR)

def generate_sample_csv():
    """Generates a default student grades CSV file if not present."""
    ensure_uploads_dir()
    sample_path = os.path.join(UPLOADS_DIR, "sample_student_grades.csv")
    if not os.path.exists(sample_path):
        data = {
            "student_id": ["USN101", "USN102", "USN103", "USN104", "USN105", "USN106", "USN107", "USN108"],
            "name": ["Alice Johnson", "Bob Smith", "Charlie Davis", "Diana Prince", "Ethan Hunt", "Fiona Gallagher", "George Clark", "Hannah Abbott"],
            "Mathematics": [88, 72, 95, 61, 79, 90, 85, 74],
            "Science": [92, 65, 89, 78, 83, 94, 76, 81],
            "English": [85, 80, 92, 70, 75, 88, 82, 79],
            "Programming": [95, 68, 98, 55, 80, 92, 89, 70]
        }
        df = pd.DataFrame(data)
        df.to_csv(sample_path, index=False)
        print("Sample student grades CSV seeded successfully.")

def get_base64_chart(fig):
    """Converts a Matplotlib figure into a base64 string to embed in HTML."""
    buf = io.BytesIO()
    fig.savefig(buf, format='png', bbox_inches='tight', dpi=100)
    buf.seek(0)
    img_b64 = base64.b64encode(buf.read()).decode('utf-8')
    plt.close(fig)
    return img_b64

@analytics_bp.route('/analytics', methods=['GET'])
def analytics_page():
    """Loads the spreadsheet analyzer, computes descriptive stats, and renders charts."""
    ensure_uploads_dir()
    generate_sample_csv()
    
    filename = request.args.get('file')
    
    if not filename:
        # Default to the sample dataset for initial load
        filename = "sample_student_grades.csv"
        
    csv_path = os.path.join(UPLOADS_DIR, filename)
    
    # Check if file exists
    if not os.path.exists(csv_path):
        flash(f"Data file '{filename}' was not found.", "error")
        return render_template('analytics.html', stats=None)
        
    try:
        # 1. Load CSV with Pandas
        df = pd.read_csv(csv_path)
        
        # 2. Extract numerical columns (excluding student_id, name)
        num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        
        if not num_cols:
            flash("The uploaded CSV has no numerical columns for grade performance calculation!", "error")
            return render_template('analytics.html', stats=None)
            
        # 3. Calculate Descriptive Statistics using NumPy & Pandas
        # Row-level calculations
        df['Overall_Average'] = df[num_cols].mean(axis=1)
        
        # Column-level stats
        subjects_stats = []
        for col in num_cols:
            subjects_stats.append({
                'subject': col,
                'mean': round(df[col].mean(), 2),
                'median': round(df[col].median(), 2),
                'std': round(df[col].std(), 2),
                'min': int(df[col].min()),
                'max': int(df[col].max())
            })
            
        # Top 3 performers
        top_performers = df.sort_values(by='Overall_Average', ascending=False).head(3).to_dict(orient='records')
        
        # General stats
        total_students = len(df)
        class_average = round(df['Overall_Average'].mean(), 2)
        
        # 4. Generate Matplotlib Charts
        # Chart 1: Bar chart comparing average scores per subject
        fig1, ax1 = plt.subplots(figsize=(6, 4))
        means = [s['mean'] for s in subjects_stats]
        bar_colors = ['#3b82f6', '#ef4444', '#10b981', '#f59e0b']
        bars = ax1.bar(num_cols, means, color=bar_colors[:len(num_cols)], edgecolor='grey', alpha=0.85)
        ax1.set_ylabel('Mean Marks Value')
        ax1.set_title('Average Performance by Subject', fontweight='bold', fontsize=12)
        ax1.set_ylim(0, 100)
        # Add labels on top of bars
        for bar in bars:
            height = bar.get_height()
            ax1.annotate(f'{height:.1f}',
                        xy=(bar.get_x() + bar.get_width() / 2, height),
                        xytext=(0, 3),  # 3 points vertical offset
                        textcoords="offset points",
                        ha='center', va='bottom')
        chart1_b64 = get_base64_chart(fig1)
        
        # Chart 2: Histogram distribution of Class Average Marks
        fig2, ax2 = plt.subplots(figsize=(6, 4))
        n_bins = min(5, len(df))
        ax2.hist(df['Overall_Average'], bins=n_bins, color='#8b5cf6', edgecolor='white', alpha=0.8)
        ax2.set_xlabel('Overall Average Marks')
        ax2.set_ylabel('Student Density Count')
        ax2.set_title('Overall Performance Distribution', fontweight='bold', fontsize=12)
        chart2_b64 = get_base64_chart(fig2)
        
        # Prepare list of uploaded spreadsheets for dropdown filter
        available_files = [f for f in os.listdir(UPLOADS_DIR) if f.endswith('.csv')]
        
        return render_template(
            'analytics.html',
            stats={
                'filename': filename,
                'total_students': total_students,
                'class_average': class_average,
                'subjects_stats': subjects_stats,
                'top_performers': top_performers,
                'chart1': chart1_b64,
                'chart2': chart2_b64
            },
            available_files=available_files
        )
        
    except Exception as e:
        flash(f"Error processing CSV analytics: {str(e)}", "error")
        return render_template('analytics.html', stats=None)

@analytics_bp.route('/analytics/upload', methods=['POST'])
def upload_csv():
    """Saves user-uploaded CSV spreadsheets for immediate analysis."""
    ensure_uploads_dir()
    
    if 'csv_file' not in request.files:
        flash("No file part in upload request!", "error")
        return redirect(url_for('analytics.analytics_page'))
        
    file = request.files['csv_file']
    if file.filename == '':
        flash("No CSV file selected for upload!", "error")
        return redirect(url_for('analytics.analytics_page'))
        
    if file and file.filename.endswith('.csv'):
        # Sanitize filename
        filename = os.path.basename(file.filename)
        dest_path = os.path.join(UPLOADS_DIR, filename)
        try:
            file.save(dest_path)
            flash(f"Successfully uploaded and analyzed '{filename}'!", "success")
            return redirect(url_for('analytics.analytics_page', file=filename))
        except Exception as e:
            flash(f"Failed to save CSV file: {str(e)}", "error")
    else:
        flash("Unsupported File Type: Please upload a valid CSV file (.csv)!", "error")
        
    return redirect(url_for('analytics.analytics_page'))

@analytics_bp.route('/analytics/reset-sample', methods=['POST'])
def reset_sample_csv():
    """Forces regeneration and load of the default student spreadsheet."""
    sample_path = os.path.join(UPLOADS_DIR, "sample_student_grades.csv")
    if os.path.exists(sample_path):
        try:
            os.remove(sample_path)
        except Exception:
            pass
    generate_sample_csv()
    flash("Default sample dataset has been reset.", "success")
    return redirect(url_for('analytics.analytics_page', file="sample_student_grades.csv"))
