# File: create_chapter6_pdf.py
# Purpose: Generates the exact Chapter 6 Software Testing PDF matching JSPM'S RSCOE page layout and font styles.
# Description: Produces Pages 36-40 with exact borders, footers, bullet structures, and test cases for TranSecure.

import os
import shutil
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak
)
from reportlab.pdfgen import canvas

class RSCOEReportCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(RSCOEReportCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        start_page_num = 36  # Chapter 6 starts on page 36

        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_decorations(self._pageNumber, start_page_num)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def draw_decorations(self, page_index, start_page_num):
        width, height = A4

        # Page Border (clean 1pt black rectangle matching RSCOE format)
        self.setLineWidth(1)
        self.setStrokeColorRGB(0, 0, 0)
        self.rect(38, 38, width - 76, height - 76, stroke=1, fill=0)

        # Bottom Footer
        self.setFont('Times-Roman', 10.5)
        # Left footer string
        self.drawString(54, 50, 'JSPM’S RSCOE, Department of Computer Engineering')
        # Right footer string
        current_page = start_page_num + page_index - 1
        self.drawRightString(width - 54, 50, f'Page | {current_page}')


def build_transecure_testing_pdf(output_pdf_path):
    width, height = A4
    margin_x = 54
    margin_top = 54
    margin_bottom = 68

    doc = SimpleDocTemplate(
        output_pdf_path,
        pagesize=A4,
        leftMargin=margin_x,
        rightMargin=margin_x,
        topMargin=margin_top,
        bottomMargin=margin_bottom
    )

    styles = getSampleStyleSheet()

    # Academic Typography Settings
    ch_title_style = ParagraphStyle(
        'ChapterTitle',
        fontName='Times-Bold',
        fontSize=14,
        leading=18,
        spaceAfter=14,
        alignment=0
    )

    sec_title_style = ParagraphStyle(
        'SectionTitle',
        fontName='Times-Bold',
        fontSize=12.5,
        leading=16,
        spaceAfter=14,
        alignment=0
    )

    test_heading_style = ParagraphStyle(
        'TestHeading',
        fontName='Times-Bold',
        fontSize=11.5,
        leading=15,
        spaceBefore=8,
        spaceAfter=4
    )

    bullet_label_style = ParagraphStyle(
        'BulletLabel',
        fontName='Times-Bold',
        fontSize=11,
        leading=14.5,
        leftIndent=12,
        spaceBefore=4,
        spaceAfter=3
    )

    body_text_style = ParagraphStyle(
        'BodyTextCustom',
        fontName='Times-Roman',
        fontSize=11,
        leading=14.5,
        leftIndent=24,
        spaceBefore=1,
        spaceAfter=4
    )

    status_style = ParagraphStyle(
        'StatusStyle',
        fontName='Times-Roman',
        fontSize=11,
        leading=14.5,
        leftIndent=24,
        spaceBefore=1,
        spaceAfter=10
    )

    story = []

    # ==========================================
    # PAGE 36: Title & Test Cases 6.2.1, 6.2.2
    # ==========================================
    story.append(Paragraph('6 Software Testing', ch_title_style))
    story.append(Paragraph('6.1 Test Cases and Test Result', sec_title_style))

    # 6.2.1 Backend API Availability
    story.append(Paragraph('6.2.1 Backend API Availability', test_heading_style))
    story.append(Paragraph('&bull; &nbsp;<b>Description</b>', bullet_label_style))
    story.append(Paragraph('Verify that the Flask REST API backend successfully runs, initializes the database connection pool, and responds to health and authentication requests.', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Test Step</b>', bullet_label_style))
    story.append(Paragraph('1. Launch application containers via <code>docker compose up -d</code>.', body_text_style))
    story.append(Paragraph('2. Send GET request to <code>/api/banking/dashboard</code>.', body_text_style))
    story.append(Paragraph('3. Check container health status and HTTP response code.', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Expected Result</b>', bullet_label_style))
    story.append(Paragraph('The system should return HTTP 401 Unauthorized indicating route availability, and Docker health report indicates MySQL healthy on port 3309.', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Status</b>', bullet_label_style))
    story.append(Paragraph('Pass', status_style))

    # 6.2.2 User Authentication and Session Security
    story.append(Paragraph('6.2.2 User Authentication and Session Security', test_heading_style))
    story.append(Paragraph('&bull; &nbsp;<b>Description</b>', bullet_label_style))
    story.append(Paragraph('Verify that the authentication service validates bcrypt password hashes and issues encrypted JSON Web Tokens (JWT) for authorized banking sessions.', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Test Step</b>', bullet_label_style))
    story.append(Paragraph('1. Submit valid credentials (<code>{"username": "user3", "password": "password123"}</code>) to <code>/api/auth/login</code>.', body_text_style))
    story.append(Paragraph('2. Verify that a signed JWT bearer token and user object are returned.', body_text_style))
    story.append(Paragraph('3. Submit invalid credentials and verify rejection.', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Expected Result</b>', bullet_label_style))
    story.append(Paragraph('System returns HTTP 200 with JWT access token for valid login. Invalid credentials return HTTP 401 with "Invalid username or password".', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Status</b>', bullet_label_style))
    story.append(Paragraph('Pass', status_style))

    # Force Page Break to match Page 37 exactly
    story.append(PageBreak())

    # ==========================================
    # PAGE 37: 6.2.3, 6.2.4, 6.2.5 (First Half)
    # ==========================================
    # 6.2.3 Contextual Anomaly Feature Extraction
    story.append(Paragraph('6.2.3 Contextual Anomaly Feature Extraction', test_heading_style))
    story.append(Paragraph('&bull; &nbsp;<b>Description</b>', bullet_label_style))
    story.append(Paragraph('Verify that the system extracts the 5-dimensional feature vector <i>X = [A, L, D, T, F]</i> based on transaction parameters, spherical Haversine distance, and 60-minute velocity.', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Test Step</b>', bullet_label_style))
    story.append(Paragraph('1. Submit transfer initiation payload with Amount = Rs. 45,000, Location = Mumbai (19.0760, 72.8777), Device = DEV-UNKNOWN, Channel = NEFT.', body_text_style))
    story.append(Paragraph('2. Send POST request to <code>/api/banking/transfer/initiate</code>.', body_text_style))
    story.append(Paragraph('3. Observe computed anomaly feature values in returned response.', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Expected Result</b>', bullet_label_style))
    story.append(Paragraph('The system computes normalized anomaly scores: Amount Anomaly A &gt; 0.70, Location Anomaly L &approx; 0.12, Device Anomaly D = 1.00, Channel T = 0.50, and Frequency F = 0.10.', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Status</b>', bullet_label_style))
    story.append(Paragraph('Pass', status_style))

    # 6.2.4 Machine Learning Risk Evaluation (Eq. 5)
    story.append(Paragraph('6.2.4 Machine Learning Risk Evaluation (Eq. 5)', test_heading_style))
    story.append(Paragraph('&bull; &nbsp;<b>Description</b>', bullet_label_style))
    story.append(Paragraph('Validate that the Random Forest model evaluates the feature vector and calculates the weighted risk score: <i>R = 0.31A + 0.24L + 0.21D + 0.14T + 0.10F</i>.', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Test Step</b>', bullet_label_style))
    story.append(Paragraph('1. Submit low, medium, and high anomaly transfer payloads.', body_text_style))
    story.append(Paragraph('2. Observe risk score calculation and tier classification.', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Expected Result</b>', bullet_label_style))
    story.append(Paragraph('System assigns risk tier based on Table II thresholds (R &lt; 0.30: Low, 0.30 &le; R &lt; 0.60: Medium, R &ge; 0.60: High) and selects the adaptive authentication factor.', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Status</b>', bullet_label_style))
    story.append(Paragraph('Pass', status_style))

    # 6.2.5 Tier 1 Adaptive Verification (Low Risk — PIN) (Part 1 on Page 37)
    story.append(Paragraph('6.2.5 Tier 1 Adaptive Verification (Low Risk &mdash; PIN)', test_heading_style))
    story.append(Paragraph('&bull; &nbsp;<b>Description</b>', bullet_label_style))
    story.append(Paragraph('Verify that low-risk transactions mandate only 4-digit security PIN verification for immediate approval.', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Test Step</b>', bullet_label_style))
    story.append(Paragraph('1. Initiate transfer of Rs. 1,200 from registered home city on a trusted device.', body_text_style))
    story.append(Paragraph('2. Confirm assigned authentication layer is <code>PASSWORD_PIN</code>.', body_text_style))
    story.append(Paragraph('3. Submit 4-digit PIN "1234" to <code>/api/verification/verify-step</code>.', body_text_style))

    # Page Break to match Page 38 exactly
    story.append(PageBreak())

    # ==========================================
    # PAGE 38: 6.2.5 (Second Half), 6.2.6, 6.2.7
    # ==========================================
    # 6.2.5 (Part 2 on Page 38)
    story.append(Paragraph('&bull; &nbsp;<b>Expected Result</b>', bullet_label_style))
    story.append(Paragraph('Transaction is approved successfully, sender balance is debited, and audit record status is set to SUCCESS with auth method "Password/PIN".', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Status</b>', bullet_label_style))
    story.append(Paragraph('Pass', status_style))

    # 6.2.6 Tier 2 Multi-Factor Verification (Medium Risk — SMS OTP)
    story.append(Paragraph('6.2.6 Tier 2 Multi-Factor Verification (Medium Risk &mdash; SMS OTP)', test_heading_style))
    story.append(Paragraph('&bull; &nbsp;<b>Description</b>', bullet_label_style))
    story.append(Paragraph('Check that medium-risk transfers dynamically require secondary verification via 6-digit SMS OTP dispatched to the customer’s registered mobile number.', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Test Step</b>', bullet_label_style))
    story.append(Paragraph('1. Initiate transfer exceeding daily limit (Rs. 15,000) from a recognized device.', body_text_style))
    story.append(Paragraph('2. Confirm assigned authentication is <code>TOTP_OR_USSD</code>.', body_text_style))
    story.append(Paragraph('3. Receive 6-digit OTP code and submit with <code>auth_method: "SMS_OTP"</code>.', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Expected Result</b>', bullet_label_style))
    story.append(Paragraph('System validates OTP against stored session hash, approves the transaction, and records auth method as "SMS OTP Verification".', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Status</b>', bullet_label_style))
    story.append(Paragraph('Pass', status_style))

    # 6.2.7 Tier 3 Compulsory Hardware Token Enforcement
    story.append(Paragraph('6.2.7 Tier 3 Compulsory Hardware Token Enforcement', test_heading_style))
    story.append(Paragraph('&bull; &nbsp;<b>Description</b>', bullet_label_style))
    story.append(Paragraph('Measure system security enforcement for high-value transactions (&ge; Rs. 100,000) and high-risk anomalies.', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Test Step</b>', bullet_label_style))
    story.append(Paragraph('1. Initiate high-value transfer of Rs. 120,000.', body_text_style))
    story.append(Paragraph('2. Attempt lower-tier PIN or SMS OTP verification.', body_text_style))
    story.append(Paragraph('3. Submit 6-digit time-slot code from hardware token HW-TOKEN-9081.', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Expected Result</b>', bullet_label_style))
    story.append(Paragraph('Lower-tier PIN/OTP bypass attempts are rejected. Submission of valid hardware token code approves transaction with auth method "Hardware Token".', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Status</b>', bullet_label_style))
    story.append(Paragraph('Pass', status_style))

    # Page Break to match Page 39 exactly
    story.append(PageBreak())

    # ==========================================
    # PAGE 39: 6.2.8 Error Handling & Brute Force
    # ==========================================
    story.append(Paragraph('6.2.8 Error Handling and Brute-Force Lockout Protection', test_heading_style))
    story.append(Paragraph('&bull; &nbsp;<b>Description</b>', bullet_label_style))
    story.append(Paragraph('Verify the system’s reaction when consecutive failed verification attempts or session timeouts occur.', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Test Step</b>', bullet_label_style))
    story.append(Paragraph('1. Initiate a transfer requiring multi-layer verification.', body_text_style))
    story.append(Paragraph('2. Submit incorrect verification codes 3 times consecutively.', body_text_style))
    story.append(Paragraph('3. Observe session status and query database security alerts table.', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Expected Result</b>', bullet_label_style))
    story.append(Paragraph('The system should terminate the transaction with HTTP 403 Forbidden: <i>"Exceeded maximum failed verification attempts (3/3). Transaction terminated for security."</i> and record an automated BRUTE_FORCE_PREVENTION security incident.', body_text_style))
    story.append(Paragraph('&bull; &nbsp;<b>Status</b>', bullet_label_style))
    story.append(Paragraph('Pass', status_style))

    # Page Break to match Page 40 exactly
    story.append(PageBreak())

    # ==========================================
    # PAGE 40: CHAPTER 7 RESULTS (Divider Page)
    # ==========================================
    ch7_title_style = ParagraphStyle(
        'Ch7Title',
        fontName='Times-Bold',
        fontSize=20,
        leading=26,
        alignment=1,
        spaceBefore=250,
        spaceAfter=14
    )
    ch7_sub_style = ParagraphStyle(
        'Ch7Sub',
        fontName='Times-Bold',
        fontSize=20,
        leading=26,
        alignment=1
    )
    story.append(Paragraph('CHAPTER 7', ch7_title_style))
    story.append(Paragraph('RESULTS', ch7_sub_style))

    doc.build(story, canvasmaker=RSCOEReportCanvas)
    print(f"Successfully generated: {output_pdf_path}")

if __name__ == '__main__':
    target = r'E:\final\RiskBankingApp\Chapter_6_Software_Testing_TranSecure.pdf'
    build_transecure_testing_pdf(target)
    # Also place directly in workspace root
    shutil.copy(target, r'E:\final\Chapter_6_Software_Testing_TranSecure.pdf')
    print("Copied to: E:\\final\\Chapter_6_Software_Testing_TranSecure.pdf")
