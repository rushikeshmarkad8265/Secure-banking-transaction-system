/*
 * Line 1: Transfer component handling fund transfer inputs, risk evaluation, and modal trigger.
 * Line 2: Collects transaction context parameters, calls risk assessment API, and launches adaptive auth.
 * Line 3: Serves as the interactive execution point for the risk-based authentication framework.
 */

import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { ApiService } from '../../services/api.service';
import { VerificationModalComponent } from '../verification-modal/verification-modal.component';

@Component({
  selector: 'app-transfer',
  standalone: true,
  imports: [CommonModule, FormsModule, VerificationModalComponent],
  templateUrl: './transfer.component.html',
  styleUrls: ['./transfer.component.css']
})
export class TransferComponent implements OnInit {
  private api = inject(ApiService);
  private router = inject(Router);

  accounts: any[] = [];
  selectedAccount = '';
  receiverAccount = '100120240002';
  amount = 1500;
  transactionType = 'UPI';

  locationCity = 'Pune';
  latitude = 18.520430;
  longitude = 73.856744;

  deviceIdentifier = 'DEV-RAHUL-LAPTOP';

  isLoading = false;
  errorMessage = '';
  riskResult: any = null;
  showModal = false;

  ngOnInit(): void {
    this.api.getDashboard().subscribe({
      next: (res) => {
        if (res.needs_pin_setup) {
          this.router.navigate(['/dashboard']);
          return;
        }
        this.accounts = res.accounts;
        if (this.accounts.length > 0) {
          this.selectedAccount = this.accounts[0].account_number;
        }
      }
    });
  }

  onLocationChange(city: string): void {
    this.locationCity = city;
    if (city === 'Pune') {
      this.latitude = 18.520430;
      this.longitude = 73.856744;
    } else if (city === 'Mumbai') {
      this.latitude = 19.075984;
      this.longitude = 72.877656;
    } else if (city === 'Delhi') {
      this.latitude = 28.613939;
      this.longitude = 77.209021;
    } else if (city === 'London') {
      this.latitude = 51.507351;
      this.longitude = -0.127758;
    }
  }

  setScenario(type: 'low' | 'med' | 'high'): void {
    if (type === 'low') {
      this.amount = 1200;
      this.transactionType = 'UPI';
      this.onLocationChange('Pune');
      this.deviceIdentifier = 'DEV-RAHUL-LAPTOP';
    } else if (type === 'med') {
      this.amount = 45000;
      this.transactionType = 'NEFT';
      this.onLocationChange('Mumbai');
      this.deviceIdentifier = 'DEV-RAHUL-MOBILE';
    } else {
      this.amount = 125000;
      this.transactionType = 'RTGS';
      this.onLocationChange('Delhi');
      this.deviceIdentifier = 'DEV-UNRECOGNIZED-X';
    }
  }

  initiate(): void {
    this.errorMessage = '';
    this.isLoading = true;

    const payload = {
      sender_account: this.selectedAccount,
      receiver_account: this.receiverAccount,
      amount: this.amount,
      transaction_type: this.transactionType,
      location_city: this.locationCity,
      latitude: this.latitude,
      longitude: this.longitude,
      device_identifier: this.deviceIdentifier
    };

    this.api.initiateTransfer(payload).subscribe({
      next: (res) => {
        this.isLoading = false;
        this.riskResult = res;
        this.showModal = true;
      },
      error: (err) => {
        this.isLoading = false;
        this.errorMessage = err.error?.error || 'Failed to evaluate transaction risk.';
      }
    });
  }

  onModalComplete(result: any): void {
    this.showModal = false;
    if (result.status === 'APPROVED') {
      alert('Transaction Approved & Processed Successfully!');
      this.router.navigate(['/dashboard']);
    } else {
      alert('Transaction Failed / Authentication Rejected.');
      this.router.navigate(['/dashboard']);
    }
  }

  onModalClose(): void {
    this.showModal = false;
  }
}
