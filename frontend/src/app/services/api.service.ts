/*
 * Line 1: Central HTTP communication service connecting Angular to the Flask backend API.
 * Line 2: Attaches JWT Bearer authorization headers and sends requests for banking actions.
 * Line 3: Coordinates risk assessment, transfer execution, phone verification, and adaptive auth calls.
 */

import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable } from 'rxjs';
import { AuthService } from './auth.service';

@Injectable({
  providedIn: 'root'
})
export class ApiService {
  private http = inject(HttpClient);
  private auth = inject(AuthService);
  private baseUrl = '/api';

  private getHeaders(): HttpHeaders {
    const token = this.auth.getToken();
    return new HttpHeaders({
      'Content-Type': 'application/json',
      'Authorization': token ? `Bearer ${token}` : '',
      'X-Requested-With': 'XMLHttpRequest',
      'X-Request-Timestamp': Date.now().toString()
    });
  }

  login(credentials: { username: string; password: string }): Observable<any> {
    return this.http.post(`${this.baseUrl}/auth/login`, credentials);
  }

  getDashboard(): Observable<any> {
    return this.http.get(`${this.baseUrl}/banking/dashboard`, { headers: this.getHeaders() });
  }

  getTransactions(): Observable<any> {
    return this.http.get(`${this.baseUrl}/banking/transactions`, { headers: this.getHeaders() });
  }

  initiateTransfer(payload: any): Observable<any> {
    return this.http.post(`${this.baseUrl}/banking/transfer/initiate`, payload, { headers: this.getHeaders() });
  }

  verifyStep(payload: any): Observable<any> {
    return this.http.post(`${this.baseUrl}/verification/verify-step`, payload, { headers: this.getHeaders() });
  }

  getSimulationCodes(): Observable<any> {
    return this.http.get(`${this.baseUrl}/verification/simulation-codes`, { headers: this.getHeaders() });
  }

  setDailyLimit(payload: any): Observable<any> {
    return this.http.post(`${this.baseUrl}/banking/set-daily-limit`, payload, { headers: this.getHeaders() });
  }

  getTotpSetup(): Observable<any> {
    return this.http.get(`${this.baseUrl}/verification/totp-setup`, { headers: this.getHeaders() });
  }

  verifyAndLinkTotp(payload: { code: string }): Observable<any> {
    return this.http.post(`${this.baseUrl}/verification/totp-verify-link`, payload, { headers: this.getHeaders() });
  }

  sendPhoneOtp(phone: string): Observable<any> {
    return this.http.post(`${this.baseUrl}/banking/phone-otp/send`, { phone }, { headers: this.getHeaders() });
  }

  verifyPhoneOtp(phone: string, code: string): Observable<any> {
    return this.http.post(`${this.baseUrl}/banking/phone-otp/verify`, { phone, code }, { headers: this.getHeaders() });
  }

  resendTransferOtp(transferToken: string): Observable<any> {
    return this.http.post(`${this.baseUrl}/banking/transfer/resend-otp`, { transfer_token: transferToken }, { headers: this.getHeaders() });
  }

  getWebAuthnStatus(): Observable<any> {
    return this.http.get(`${this.baseUrl}/verification/webauthn/status`, { headers: this.getHeaders() });
  }

  getWebAuthnRegOptions(): Observable<any> {
    return this.http.post(`${this.baseUrl}/verification/webauthn/register-options`, {}, { headers: this.getHeaders() });
  }

  verifyWebAuthnReg(credential: any): Observable<any> {
    return this.http.post(`${this.baseUrl}/verification/webauthn/register-verify`, credential, { headers: this.getHeaders() });
  }

  getWebAuthnAuthOptions(): Observable<any> {
    return this.http.post(`${this.baseUrl}/verification/webauthn/auth-options`, {}, { headers: this.getHeaders() });
  }

  verifyWebAuthnTransfer(payload: { transfer_token: string; credential: any }): Observable<any> {
    return this.http.post(`${this.baseUrl}/verification/webauthn/verify-transfer`, payload, { headers: this.getHeaders() });
  }

  getPinStatus(): Observable<any> {
    return this.http.get(`${this.baseUrl}/verification/pin/status`, { headers: this.getHeaders() });
  }

  setupTransactionPin(payload: { pin: string; confirm_pin: string }): Observable<any> {
    return this.http.post(`${this.baseUrl}/verification/pin/setup`, payload, { headers: this.getHeaders() });
  }

  pairHardwareToken(hardwareTokenId: string = 'HW-TOKEN-9081'): Observable<any> {
    return this.http.post(`${this.baseUrl}/verification/hardware-token/pair`, { hardware_token_id: hardwareTokenId }, { headers: this.getHeaders() });
  }
}
