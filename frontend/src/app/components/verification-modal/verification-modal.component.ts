/*
 * Line 1: Adaptive verification modal component dynamically rendering required security factors.
 * Line 2: Displays risk feature breakdown and verifies PIN, SMS OTP, TOTP, or Hardware Token.
 * Line 3: Implements the adaptive multi-layer authentication decision engine from the research paper.
 */

import { Component, Input, Output, EventEmitter, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../services/api.service';

@Component({
  selector: 'app-verification-modal',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './verification-modal.component.html',
  styleUrls: ['./verification-modal.component.css']
})
export class VerificationModalComponent implements OnInit {
  private api = inject(ApiService);

  @Input() riskData: any;
  @Output() verified = new EventEmitter<any>();
  @Output() cancelled = new EventEmitter<void>();

  authMethodTab = 'SMS_OTP';
  inputCode = '';
  isVerifying = false;
  errorMessage = '';
  resendSuccessMsg = '';
  isResending = false;

  showGoogleAuthQr = false;
  totpSetupData: any = null;

  ngOnInit(): void {
    if (this.riskData?.required_auth_type === 'TOTP_OR_USSD') {
      this.authMethodTab = 'SMS_OTP';
    }
  }

  toggleGoogleAuthQr(): void {
    this.showGoogleAuthQr = !this.showGoogleAuthQr;
    if (this.showGoogleAuthQr && !this.totpSetupData) {
      this.api.getTotpSetup().subscribe({
        next: (res) => {
          this.totpSetupData = res;
        },
        error: () => {}
      });
    }
  }

  resendOtp(): void {
    if (!this.riskData?.transfer_token) return;
    this.isResending = true;
    this.resendSuccessMsg = '';
    this.errorMessage = '';
    this.api.resendTransferOtp(this.riskData.transfer_token).subscribe({
      next: (res) => {
        this.isResending = false;
        this.resendSuccessMsg = res.message || 'New OTP sent to your registered mobile!';
        if (res.otp_hint) {
          this.riskData.otp_hint = res.otp_hint;
          this.riskData.ussd_code_hint = res.otp_hint;
        }
      },
      error: (err) => {
        this.isResending = false;
        this.errorMessage = err.error?.error || 'Failed to resend OTP.';
      }
    });
  }

  submitVerification(): void {
    this.errorMessage = '';
    this.resendSuccessMsg = '';
    this.isVerifying = true;

    let selectedMethod = 'PIN';
    if (this.riskData?.required_auth_type === 'PASSWORD_PIN') {
      selectedMethod = 'PIN';
    } else if (this.riskData?.required_auth_type === 'TOTP_OR_USSD') {
      selectedMethod = this.authMethodTab;
    } else {
      selectedMethod = 'HARDWARE_TOKEN';
    }

    const payload = {
      transfer_token: this.riskData.transfer_token,
      auth_method: selectedMethod,
      code: this.inputCode
    };

    this.api.verifyStep(payload).subscribe({
      next: (res) => {
        this.isVerifying = false;
        this.verified.emit(res);
      },
      error: (err) => {
        this.isVerifying = false;
        this.errorMessage = err.error?.error || 'Verification failed. Incorrect code entered.';
      }
    });
  }

  close(): void {
    this.cancelled.emit();
  }
}
