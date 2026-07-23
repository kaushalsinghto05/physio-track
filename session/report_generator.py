"""
Report Generator - Generates HTML/PDF session summary reports.

This module renders session data into HTML reports and provides PDF export functionality.
"""

import json
from typing import Dict
from jinja2 import Template
import os


class ReportGenerator:
    """
    Generates session summary reports in HTML format with optional PDF export.
    """
    
    def __init__(self, template_dir: str = 'templates'):
        """
        Initialize report generator.
        
        Args:
            template_dir: Directory containing HTML templates
        """
        self.template_dir = template_dir
    
    def generate_html_report(self, session_data: Dict) -> str:
        """
        Generate HTML report from session data.
        
        Args:
            session_data: Serialized session data from SessionTracker
            
        Returns:
            HTML string of the report
        """
        # Load the report template
        template_path = os.path.join(self.template_dir, 'report.html')
        
        with open(template_path, 'r', encoding='utf-8') as f:
            template_content = f.read()
        
        template = Template(template_content)
        
        # Prepare data for template
        context = {
            'exercise_name': session_data.get('exercise_name', 'Unknown'),
            'target_reps': session_data.get('target_reps', 0),
            'total_reps': session_data.get('total_reps', 0),
            'completion_percentage': session_data.get('completion_percentage', 0),
            'duration': session_data.get('duration', 0),
            'duration_minutes': session_data.get('duration', 0) / 60,
            'average_symmetry_delta': session_data.get('average_symmetry_delta', 0),
            'max_symmetry_delta': session_data.get('max_symmetry_delta', 0),
            'form_warnings': session_data.get('form_warnings', []),
            'warning_counts': session_data.get('warning_counts', {}),
            'rep_data': session_data.get('rep_data', []),
            'session_date': session_data.get('session_date', ''),
            'summary_text': self._generate_summary(session_data)
        }
        
        return template.render(**context)
    
    def _generate_summary(self, session_data: Dict) -> str:
        """
        Generate plain-language summary of session.
        
        Args:
            session_data: Serialized session data
            
        Returns:
            Human-readable summary string
        """
        exercise = session_data.get('exercise_name', 'Exercise')
        total_reps = session_data.get('total_reps', 0)
        target_reps = session_data.get('target_reps', 0)
        avg_delta = session_data.get('average_symmetry_delta', 0)
        max_delta = session_data.get('max_symmetry_delta', 0)
        warning_counts = session_data.get('warning_counts', {})
        
        summary = f"{exercise}: {total_reps}/{target_reps} reps completed. "
        
        if total_reps > 0:
            summary += f"Average symmetry delta: {avg_delta:.1f}°. "
            
            if max_delta > 10:
                # Find which side had more issues
                rep_data = session_data.get('rep_data', [])
                if rep_data:
                    # Analyze warnings to determine side
                    left_issues = sum(1 for rep in rep_data 
                                    for w in rep.get('warnings', []) 
                                    if 'left' in w.lower())
                    right_issues = sum(1 for rep in rep_data 
                                     for w in rep.get('warnings', []) 
                                     if 'right' in w.lower())
                    
                    if left_issues > right_issues:
                        summary += f"{max_delta:.1f}° max asymmetry detected, with more left-side issues. "
                    elif right_issues > left_issues:
                        summary += f"{max_delta:.1f}° max asymmetry detected, with more right-side issues. "
                    else:
                        summary += f"{max_delta:.1f}° max asymmetry detected. "
        
        total_warnings = sum(warning_counts.values())
        if total_warnings > 0:
            summary += f"Total form issues flagged: {total_warnings}. "
            if warning_counts['severe'] > 0:
                summary += f"{warning_counts['severe']} severe issues detected. "
        
        # Add recommendations
        if avg_delta > 15:
            summary += "Consider focusing on symmetrical movement patterns. "
        
        if warning_counts['severe'] > 2:
            summary += "Multiple severe form issues - consider reducing intensity or consulting a professional. "
        
        if total_reps >= target_reps and avg_delta < 10:
            summary += "Excellent form and consistency! "
        
        return summary
    
    def save_html_report(self, session_data: Dict, output_path: str):
        """
        Save HTML report to file.
        
        Args:
            session_data: Serialized session data
            output_path: Path to save HTML file
        """
        html_content = self.generate_html_report(session_data)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
    
    def save_json_report(self, session_data: Dict, output_path: str):
        """
        Save session data as JSON for data export.
        
        Args:
            session_data: Serialized session data
            output_path: Path to save JSON file
        """
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(session_data, f, indent=2)
    
    def generate_pdf_report(self, session_data: Dict, output_path: str):
        """
        Generate PDF report from session data.
        
        Requires weasyprint to be installed. Falls back to HTML if not available.
        
        Args:
            session_data: Serialized session data
            output_path: Path to save PDF file
        """
        try:
            from weasyprint import HTML
            
            html_content = self.generate_html_report(session_data)
            
            HTML(string=html_content).write_pdf(output_path)
            
        except ImportError:
            # weasyprint not available, save as HTML instead
            html_path = output_path.replace('.pdf', '.html')
            self.save_html_report(session_data, html_path)
            print(f"weasyprint not installed. Saved as HTML instead: {html_path}")
        except Exception as e:
            print(f"Error generating PDF: {e}")
            # Fallback to HTML
            html_path = output_path.replace('.pdf', '.html')
            self.save_html_report(session_data, html_path)
