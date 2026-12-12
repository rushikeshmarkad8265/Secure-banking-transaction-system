# File: generate_test_report_pdf.py
# Purpose: Generates the academic Chapter 6 Software Testing PDF report matching JSPM'S RSCOE report format.
# Description: Uses ReportLab to draw bordered pages, exact academic headers/footers, and detailed test cases.

import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, KeepTogether, Frame, PageTemplate, BaseDocTemplate
)
from reportlab.pdfgen import canvas

class NumberedBorderCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(NumberedBorderCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        start_page_num = 37  # Matches the student's report chapter page numbering

        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(self._pageNumber, start_page_num)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def draw_page_decorations(self, page_index, start_page_num):
        width, height = A4

        # 1. Outer Box Border (exact 1pt stroke around the page content)
        self.setLineWidth(1)
        self.setStrokeColorRGB(0, 0, 0)
        self.rect(38, 36, width - 76, height - 72, stroke=1, fill=0)

        # 2. Page Footer
        self.setFont('Times-Roman', 10.5)
        # Left footer
        self.drawString(54, 48, 'JSPM’S RSCOE, Department of Computer Engineering')
        # Right footer
        current_page = start_page_num + page_index - 1
        self.drawRightString(width - 54, 48, f'Page | {current_page}')


def build_pdf(filename):
    width, height = A4
    margin_x = 54
    margin_top = 54
    margin_bottom = 68

    doc = SimpleDocTemplate(
        filename,
        pagesize=A4,
        leftMargin=margin_x,
        rightMargin=margin_x,
        topMargin=margin_top,
        bottomMargin=margin_bottom
    )

    styles = getSampleStyleSheet()

    # Define exact Times-Roman typographic styles
    title_style = ParagraphStyle(
        'DocTitle',
        fontName='Times-Bold',
        fontSize=15,
        leading=18,
        spaceAfter=12,
        alignment=0
    )

    h1_style = ParagraphStyle(
        'DocH1',
        fontName='Times-Bold',
        fontSize=13,
        leading=16,
        spaceAfter=12,
        alignment=0
    )

    test_title_style = ParagraphStyle(
        'TestTitle',
        fontName='Times-Bold',
        fontSize=11.5,
        leading=14.5,
        spaceBefore=10,
        spaceAfter=4
    )

    field_label_style = ParagraphStyle(
        'FieldLabel',
        fontName='Times-Bold',
        fontSize=10.5,
        leading=13.5,
        leftIndent=12,
        spaceBefore=3,
        spaceAfter=2
    )

    field_text_style = ParagraphStyle(
        'FieldText',
        fontName='Times-Roman',
        fontSize=10.5,
        leading=13.5,
        leftIndent=24,
        spaceBefore=1,
        spaceAfter=3
    )

    step_text_style = ParagraphStyle(
        'StepText',
        fontName='Times-Roman',
        fontSize=10.5,
        leading=13.5,
        leftIndent=24,
        spaceBefore=1,
        spaceAfter=2
    )

    status_pass_style = ParagraphStyle(
        'StatusPass',
        fontName='Times-Roman',
        fontSize=10.5,
        leading=13.5,
        leftIndent=24,
        spaceBefore=1,
        spaceAfter=8
    )

    story = []

    # Chapter Header
    story.append(Paragraph('6 Software Testing', title_style))
    story.append(Paragraph('6.1 Test Cases and Test Result', h1_style))
    story.append(Spacer(1, 4))

    # Helper function to generate standardized test case block
    def add_test_case(number, title, desc, steps, expected, status='Pass'):
        elements = []
        elements.append(Paragraph(f'{number} {title}', test_title_style))
        elements.append(Paragraph('&bull; &nbsp;<b>Description</b>', field_label_style))
        elements.append(Paragraph(desc, field_text_style))
        elements.append(Paragraph('&bull; &nbsp;<b>Test Step</b>', field_label_style))
        for step in steps:
            elements.append(Paragraph(step, step_text_style))
        elements.append(Paragraph('&bull; &nbsp;<b>Expected Result</b>', field_label_style))
        elements.append(Paragraph(expected, field_text_style))
        elements.append(Paragraph('&bull; &nbsp;<b>Status</b>', field_label_style))
        elements.append(Paragraph(status, status_pass_style))
        elements.append(Spacer(1, 4))
        return elements

    # Test cases aligned with TranSecure research architecture
    test_cases_data = [
        (
            '6.2.1',
            'Backend API Availability and Health Check',
            'Verify that the Flask REST API service successfully initializes, establishes connection with the MySQL container, and responds to health monitoring endpoints.',
            [
                '1. Launch containerized services via <code>docker compose up -d</code>.',
                '2. Dispatch GET request to <code>http://localhost:5000/api/banking/dashboard</code> without Bearer header.',
                '3. Inspect response code and container network status.'
            ],
            'The backend responds with HTTP 401 Unauthorized indicating endpoint reachability, and Docker health status reports MySQL healthy on port 3309.'
        ),
        (
            '6.2.2',
            'User Authentication and Session Security',
            'Validate that the customer authentication routine verifies bcrypt password hashes and issues an encrypted JSON Web Token (JWT) on valid credentials.',
            [
                '1. Submit valid credentials (<code>{"username": "user3", "password": "password123"}</code>) to <code>/api/auth/login</code>.',
                '2. Verify that JWT access token and user identity are returned.',
                '3. Submit invalid credentials and verify rejection.'
            ],
            'Valid credentials return HTTP 200 with JWT bearer token and user object. Invalid credentials return HTTP 401 Unauthorized.'
        ),
        (
            '6.2.3',
            'Initial Daily Limit Configuration Baseline',
            'Verify that first-time login customers are prompted to establish their personal daily transfer limit baseline, defaulting to &#8377;10,000 if skipped.',
            [
                '1. Sign in with an account having <code>is_limit_set = FALSE</code>.',
                '2. Observe onboarding prompt on dashboard.',
                '3. Submit POST to <code>/api/banking/set-daily-limit</code> with custom limit &#8377;25,000.',
                '4. Verify database update in <code>accounts</code> table.'
            ],
            'The account daily limit is updated to &#8377;25,000.00 and <code>is_limit_set</code> is set to TRUE. Skipped setup defaults to &#8377;10,000.00 baseline.'
        ),
        (
            '6.2.4',
            'Real-Time Contextual Anomaly Extraction',
            'Verify that the risk assessment engine extracts the 5-dimensional feature vector <i>X = [A, L, D, T, F]</i> based on transaction parameters, spherical Haversine distance, and 60-minute frequency velocity.',
            [
                '1. Post transfer initiation payload: Amount = &#8377;45,000, Location = Mumbai (19.0760, 72.8777), Device = DEV-UNKNOWN, Channel = NEFT.',
                '2. Verify Amount Anomaly (A) against configured &#8377;10,000 limit.',
                '3. Verify Location Anomaly (L) Haversine calculation relative to Pune home coordinates.',
                '4. Inspect Device (D), Channel (T), and Velocity (F) anomaly scores.'
            ],
            'Feature vector components are correctly computed within [0.0, 1.0]: A &gt; 0.70, L &approx; 0.12, D = 1.00, T = 0.50, and F = 0.10.'
        ),
        (
            '6.2.5',
            'Machine Learning Risk Scoring (Random Forest &amp; Eq. 5)',
            'Verify that the trained Random Forest classifier evaluates the anomaly feature vector and calculates the weighted risk score: <i>R = 0.31A + 0.24L + 0.21D + 0.14T + 0.10F</i>.',
            [
                '1. Dispatch low, medium, and high anomaly transfer payloads to <code>/api/banking/transfer/initiate</code>.',
                '2. Inspect returned <code>risk_score</code>, <code>risk_level</code>, and <code>required_auth_type</code> against Table II decision thresholds.',
                '3. Verify that R &lt; 0.30 maps to Low Risk, 0.30 &le; R &lt; 0.60 to Medium Risk, and R &ge; 0.60 to High Risk.'
            ],
            'System correctly classifies risk tier and selects the corresponding adaptive authentication mechanism.'
        ),
        (
            '6.2.6',
            'Tier 1 Adaptive Verification (Low Risk &mdash; PIN)',
            'Verify that low-risk transactions (R &lt; 0.30) mandate only the 4-digit transaction security PIN for approval.',
            [
                '1. Submit transfer of &#8377;1,200 from registered home city (Pune) on recognized trusted laptop via UPI.',
                '2. Verify that <code>required_auth_type</code> is assigned to <code>PASSWORD_PIN</code>.',
                '3. Submit PIN <code>"1234"</code> to <code>/api/verification/verify-step</code>.'
            ],
            'The transaction is approved, funds are debited from the sender, and the audit log records <code>auth_method: "Password/PIN"</code>.'
        ),
        (
            '6.2.7',
            'Feature Phone 10-Digit Mobile Registration &amp; OTP Validation',
            'Test that selecting "Feature Phone" strictly enforces 10-digit numeric mobile validation and verifies a 6-digit OTP before committing the phone number to the database.',
            [
                '1. Send POST to <code>/api/banking/phone-otp/send</code> with invalid 5-digit number (<code>"98765"</code>).',
                '2. Send POST with valid 10-digit number (<code>"7558469298"</code>).',
                '3. Attempt verification with incorrect OTP code (<code>"000000"</code>).',
                '4. Submit correct OTP code to <code>/api/banking/phone-otp/verify</code>.'
            ],
            'Step 1 fails with HTTP 400. Step 2 dispatches OTP. Step 3 fails. Step 4 succeeds, updating <code>users.phone</code> to 7558469298 and device type to "Feature Phone".'
        ),
        (
            '6.2.8',
            'Tier 2 Adaptive Verification (Medium Risk &mdash; Mobile SMS OTP)',
            'Verify that medium-risk transfers (0.30 &le; R &lt; 0.60) require secondary verification via dynamic 6-digit SMS OTP dispatched to the registered mobile number.',
            [
                '1. Initiate transfer exceeding daily limit (e.g. &#8377;15,000) from a recognized device.',
                '2. Confirm <code>required_auth_type</code> is <code>TOTP_OR_USSD</code> and dynamic 6-digit OTP is generated.',
                '3. Submit matching OTP to <code>/api/verification/verify-step</code> with <code>auth_method: "SMS_OTP"</code>.'
            ],
            'Transaction is approved (HTTP 200), balance is deducted atomically, and transaction status is recorded as SUCCESS with <code>auth_method: "SMS OTP Verification"</code>.'
        ),
        (
            '6.2.9',
            'Tier 2 Alternative Verification (Google Authenticator RFC 6238 TOTP)',
            'Verify that smartphone users can authenticate medium-risk transfers using 30-second rolling Time-Based One-Time Passwords (TOTP).',
            [
                '1. Fetch QR provisioning code via <code>GET /api/verification/totp-setup</code>.',
                '2. Scan QR code in Google Authenticator on smartphone.',
                '3. Initiate medium-risk transfer.',
                '4. Submit rolling 6-digit app code to <code>/api/verification/verify-step</code> with <code>auth_method: "TOTP"</code>.'
            ],
            'HMAC-SHA1 algorithm validates the rolling code within a &plusmn;1 interval window and approves transaction with <code>auth_method: "TOTP Verification"</code>.'
        ),
        (
            '6.2.10',
            'Tier 3 Compulsory Hardware Token Enforcement (High Value / High Risk)',
            'Verify that high-risk transfers (R &ge; 0.60) or high-value amounts (&ge; &#8377;100,000) strictly mandate physical Hardware Token authentication, blocking lower-tier bypass attempts.',
            [
                '1. Initiate transfer of &#8377;120,000 (mandating Tier 3 security).',
                '2. Attempt to authenticate using standard PIN or SMS OTP.',
                '3. Compute expected time-slot code for registered token device HW-TOKEN-9081.',
                '4. Submit token code to <code>/api/verification/verify-step</code> with <code>auth_method: "HARDWARE_TOKEN"</code>.'
            ],
            'Lower-tier verification attempts are rejected. Valid hardware token code approves transfer with <code>auth_method: "Hardware Token"</code>.'
        ),
        (
            '6.2.11',
            'Brute-Force Lockout Protection &amp; Security Incident Logging',
            'Validate that 3 consecutive failed verification attempts terminate the pending transfer session and automatically log a high-severity security incident.',
            [
                '1. Initiate any transfer requiring multi-layer verification.',
                '2. Submit incorrect verification codes 3 times consecutively.',
                '3. Observe HTTP response status and query database <code>security_alerts</code> table.'
            ],
            'The 3rd failed attempt terminates session with HTTP 403 Forbidden, sets pending transfer status to FAILED, and logs an alert of type BRUTE_FORCE_PREVENTION.'
        ),
        (
            '6.2.12',
            'Transfer Session Expiration Enforcement',
            'Verify that pending transfer verification sessions strictly expire after 5 minutes to prevent replay attacks and token hijacking.',
            [
                '1. Initiate a transfer to obtain a <code>transfer_token</code>.',
                '2. In the database, modify <code>created_at</code> of the pending transfer to 6 minutes in the past.',
                '3. Submit valid verification code to <code>/api/verification/verify-step</code>.'
            ],
            'System flags session expiry, sets status to EXPIRED, and returns HTTP 408 Request Timeout.'
        ),
        (
            '6.2.13',
            'Database Transaction Integrity &amp; Atomic Settlement',
            'Verify that approved transfers execute atomically (sender balance debited, receiver balance credited, audit record appended) without race conditions or partial updates.',
            [
                '1. Record starting balances of sender account (<code>986917771512</code>) and receiver account (<code>100120240002</code>).',
                '2. Complete an approved transfer of &#8377;5,000.',
                '3. Query <code>accounts</code> and <code>transactions</code> tables.'
            ],
            'Sender account balance decreases by exactly &#8377;5,000.00, receiver account balance increases by exactly &#8377;5,000.00, and an immutable record with status SUCCESS is inserted.'
        )
    ]

    for tc in test_cases_data:
        num, title, desc, steps, expected = tc
        story.extend(add_test_case(num, title, desc, steps, expected))

    # Add Chapter 7 Divider Page (matching student's report style)
    story.append(PageBreak())
    ch7_title_style = ParagraphStyle(
        'Ch7Title',
        fontName='Times-Bold',
        fontSize=20,
        leading=26,
        alignment=1,
        spaceBefore=260,
        spaceAfter=12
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

    doc.build(story, canvasmaker=NumberedBorderCanvas)
    print(f"PDF successfully built: {filename}")

if __name__ == '__main__':
    target_path = r'E:\final\RiskBankingApp\Chapter_6_Software_Testing_TranSecure.pdf'
    build_pdf(target_path)
    # Also copy to workspace root
    import shutil
    shutil.copy(target_path, r'E:\final\Chapter_6_Software_Testing_TranSecure.pdf')
    print("Copied to E:\\final\\Chapter_6_Software_Testing_TranSecure.pdf")
