/*
 * Line 1: Dashboard component fetching account summary, transactions, and security alerts.
 * Line 2: Communicates with banking API to retrieve real-time balances, limits, and audit alerts.
 * Line 3: Displays customer overview interface and coordinates onboarding and device verification.
 */

import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterModule } from '@angular/router';
import { ApiService } from '../../services/api.service';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterModule],
  templateUrl: './dashboard.component.html',
  styleUrls: ['./dashboard.component.css']
})
export class DashboardComponent implements OnInit {
  private api = inject(ApiService);

  dashboardData: any = null;
  isLoading = true;
  errorMessage = '';

  showLimitModal = false;
  customLimitInput: number | null = null;
  isSavingLimit = false;

  // One-time Lifetime Low-Risk PIN Setup state
  showPinSetupModal = false;
  pinInput = '';
  confirmPinInput = '';
  isSavingPin = false;
  pinSetupError = '';
  pinSetupSuccess = false;
  generatedPinPreview = '';

  onboardingStep = 1;
  deviceType: 'SMARTPHONE' | 'FEATURE_PHONE' = 'SMARTPHONE';

  // Google Authenticator state
  linkTotpCode = '';
  totpSetupData: any = null;
  isLinkingTotp = false;
  totpLinkSuccess = false;
  totpLinkError = '';

  // Feature Phone state
  phoneInput = '';
  phoneOtpCode = '';
  isSendingPhoneOtp = false;
  isVerifyingPhoneOtp = false;
  phoneOtpSent = false;
  phoneOtpSuccess = false;
  phoneError = '';
  phoneSuccessMsg = '';
  currentDispatchedOtp = '';
  fast2smsNotice = '';

  ngOnInit(): void {
    this.loadDashboard();
  }

  loadDashboard(): void {
    this.isLoading = true;
    this.api.getDashboard().subscribe({
      next: (res) => {
        this.dashboardData = res;
        this.isLoading = false;
        if (res.user?.phone) {
          this.phoneInput = res.user.phone;
        }
        if (res.needs_pin_setup) {
          this.showPinSetupModal = true;
          this.showLimitModal = false;
        } else if (res.needs_limit_setup) {
          this.showLimitModal = true;
        }
      },
      error: (err) => {
        this.errorMessage = err.error?.error || 'Failed to load dashboard.';
        this.isLoading = false;
      }
    });
  }

  generateRandomPin(): void {
    const randomPin = Math.floor(1000 + Math.random() * 9000).toString();
    this.pinInput = randomPin;
    this.confirmPinInput = randomPin;
    this.generatedPinPreview = randomPin;
    this.pinSetupError = '';
  }

  saveTransactionPin(): void {
    const cleanPin = (this.pinInput || '').trim();
    const cleanConfirm = (this.confirmPinInput || '').trim();
    this.pinSetupError = '';

    if (!/^\d{4,6}$/.test(cleanPin)) {
      this.pinSetupError = 'Transaction PIN must be 4 to 6 numeric digits.';
      return;
    }
    if (cleanPin !== cleanConfirm) {
      this.pinSetupError = 'PIN and Confirm PIN do not match.';
      return;
    }

    this.isSavingPin = true;
    this.api.setupTransactionPin({ pin: cleanPin, confirm_pin: cleanConfirm }).subscribe({
      next: () => {
        this.isSavingPin = false;
        this.pinSetupSuccess = true;
        this.pinInput = '';
        this.confirmPinInput = '';
        this.generatedPinPreview = '';
        if (this.dashboardData) {
          this.dashboardData.needs_pin_setup = false;
          this.dashboardData.is_pin_set = true;
        }
        setTimeout(() => {
          this.showPinSetupModal = false;
          this.pinSetupSuccess = false;
          if (this.dashboardData?.needs_limit_setup) {
            this.showLimitModal = true;
          }
        }, 1000);
      },
      error: (err) => {
        this.isSavingPin = false;
        this.pinSetupError = err.error?.error || 'Failed to save transaction PIN.';
      }
    });
  }

  openLimitModal(): void {
    this.customLimitInput = this.dashboardData?.accounts?.[0]?.daily_limit || null;
    this.onboardingStep = 1;
    this.showLimitModal = true;
  }

  openAuthenticatorModal(initialDevice: 'SMARTPHONE' | 'FEATURE_PHONE' = 'SMARTPHONE'): void {
    this.deviceType = initialDevice;
    this.onboardingStep = 2;
    this.showLimitModal = true;
    if (initialDevice === 'SMARTPHONE') {
      this.fetchTotpSetup();
    }
  }

  selectDeviceType(type: 'SMARTPHONE' | 'FEATURE_PHONE'): void {
    this.deviceType = type;
    this.phoneError = '';
    this.phoneSuccessMsg = '';
    this.totpLinkError = '';
    if (type === 'SMARTPHONE' && !this.totpSetupData) {
      this.fetchTotpSetup();
    }
  }

  fetchTotpSetup(): void {
    this.api.getTotpSetup().subscribe({
      next: (res) => {
        this.totpSetupData = res;
      },
      error: () => {}
    });
  }

  saveCustomLimit(): void {
    if (!this.customLimitInput || this.customLimitInput <= 0) {
      alert('Please enter a valid transfer limit amount.');
      return;
    }
    this.isSavingLimit = true;
    this.api.setDailyLimit({
      account_number: this.dashboardData?.accounts?.[0]?.account_number,
      daily_limit: this.customLimitInput,
      skip: false
    }).subscribe({
      next: () => {
        this.isSavingLimit = false;
        if (this.dashboardData?.needs_limit_setup) {
          this.onboardingStep = 2;
          this.fetchTotpSetup();
        } else {
          this.showLimitModal = false;
          this.loadDashboard();
        }
      },
      error: (err) => {
        this.isSavingLimit = false;
        alert(err.error?.error || 'Failed to update limit.');
      }
    });
  }

  skipLimitSetup(): void {
    this.isSavingLimit = true;
    this.api.setDailyLimit({
      account_number: this.dashboardData?.accounts?.[0]?.account_number,
      skip: true
    }).subscribe({
      next: () => {
        this.isSavingLimit = false;
        if (this.dashboardData?.needs_limit_setup) {
          this.onboardingStep = 2;
          this.fetchTotpSetup();
        } else {
          this.showLimitModal = false;
          this.loadDashboard();
        }
      },
      error: (err) => {
        this.isSavingLimit = false;
        alert(err.error?.error || 'Failed to apply default limit.');
      }
    });
  }

  verifyAndLinkAuthenticator(): void {
    this.totpLinkError = '';
    if (!this.linkTotpCode || this.linkTotpCode.length !== 6) {
      this.totpLinkError = 'Please enter the 6-digit code shown in Google Authenticator.';
      return;
    }
    this.isLinkingTotp = true;
    this.api.verifyAndLinkTotp({ code: this.linkTotpCode }).subscribe({
      next: () => {
        this.isLinkingTotp = false;
        this.totpLinkSuccess = true;
        setTimeout(() => {
          this.showLimitModal = false;
          this.loadDashboard();
        }, 1500);
      },
      error: (err) => {
        this.isLinkingTotp = false;
        this.totpLinkError = err.error?.error || 'Verification failed. Please check the code.';
      }
    });
  }

  sendFeaturePhoneOtp(): void {
    const clean = (this.phoneInput || '').trim();
    if (!/^\d{10}$/.test(clean)) {
      this.phoneError = 'Invalid phone number. Please enter exactly 10 digits (e.g. 9876543210).';
      return;
    }
    this.phoneError = '';
    this.phoneSuccessMsg = '';
    this.isSendingPhoneOtp = true;
    this.api.sendPhoneOtp(clean).subscribe({
      next: (res) => {
        this.isSendingPhoneOtp = false;
        this.phoneOtpSent = true;
        this.phoneSuccessMsg = res.message || `OTP sent to +91 ${clean}`;
        this.currentDispatchedOtp = res.simulated_otp || res.sms_status?.otp || '';
        this.fast2smsNotice = res.sms_status?.gateway_notice || '';
      },
      error: (err) => {
        this.isSendingPhoneOtp = false;
        this.phoneError = err.error?.error || 'Failed to send OTP. Please try again.';
      }
    });
  }

  autoFillPhoneOtp(): void {
    if (this.currentDispatchedOtp) {
      this.phoneOtpCode = this.currentDispatchedOtp;
    }
  }

  verifyFeaturePhoneOtp(): void {
    const cleanPhone = (this.phoneInput || '').trim();
    const cleanCode = (this.phoneOtpCode || '').trim();
    if (!/^\d{10}$/.test(cleanPhone)) {
      this.phoneError = 'Please enter a valid 10-digit phone number.';
      return;
    }
    if (!cleanCode || cleanCode.length !== 6) {
      this.phoneError = 'Please enter the 6-digit verification code sent via SMS.';
      return;
    }
    this.phoneError = '';
    this.isVerifyingPhoneOtp = true;
    this.api.verifyPhoneOtp(cleanPhone, cleanCode).subscribe({
      next: (res) => {
        this.isVerifyingPhoneOtp = false;
        this.phoneOtpSuccess = true;
        this.phoneSuccessMsg = res.message || 'Mobile number verified and registered successfully!';
        setTimeout(() => {
          this.showLimitModal = false;
          this.loadDashboard();
        }, 1500);
      },
      error: (err) => {
        this.isVerifyingPhoneOtp = false;
        this.phoneError = err.error?.error || 'Verification failed. Incorrect code entered.';
      }
    });
  }

  closeOnboarding(): void {
    this.showLimitModal = false;
    this.loadDashboard();
  }
}
