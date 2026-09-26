/*
 * Line 1: Login component controlling user authentication input, captcha, and credential validation.
 * Line 2: Collects Customer ID, IPIN, validates security captcha, and redirects to dashboard.
 * Line 3: Delivers an authentic commercial retail internet banking authentication experience.
 */

import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { ApiService } from '../../services/api.service';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './login.component.html',
  styleUrls: ['./login.component.css']
})
export class LoginComponent implements OnInit {
  private api = inject(ApiService);
  private auth = inject(AuthService);
  private router = inject(Router);

  username = '';
  password = '';
  captchaInput = '';
  captchaCode = '';
  errorMessage = '';
  isLoading = false;
  showPassword = false;
  useVirtualKeyboard = false;

  ngOnInit(): void {
    this.auth.logout();
    this.refreshCaptcha();
  }

  refreshCaptcha(): void {
    const chars = '23456789ABCDEFGHJKLMNPQRSTUVWXYZ';
    let code = '';
    for (let i = 0; i < 5; i++) {
      code += chars.charAt(Math.floor(Math.random() * chars.length));
    }
    this.captchaCode = code;
    this.captchaInput = '';
  }

  togglePassword(): void {
    this.showPassword = !this.showPassword;
  }

  quickFill(user: string): void {
    this.username = user;
    this.password = 'password123';
    this.captchaInput = this.captchaCode;
  }

  onSubmit(): void {
    this.errorMessage = '';

    if (!this.username.trim() || !this.password.trim()) {
      this.errorMessage = 'Please enter your Customer ID / User ID and Password.';
      return;
    }

    if (!this.captchaInput || this.captchaInput.trim().toUpperCase() !== this.captchaCode.toUpperCase()) {
      this.errorMessage = 'Incorrect Security Captcha characters. Please enter the characters shown in the image.';
      this.refreshCaptcha();
      return;
    }

    this.isLoading = true;
    this.api.login({ username: this.username.trim(), password: this.password }).subscribe({
      next: (res) => {
        this.auth.setSession(res.token, res.user);
        this.isLoading = false;
        this.router.navigate(['/dashboard']);
      },
      error: (err) => {
        this.isLoading = false;
        this.errorMessage = err.error?.error || 'Invalid Customer ID or Password. Please try again.';
        this.refreshCaptcha();
      }
    });
  }
}
