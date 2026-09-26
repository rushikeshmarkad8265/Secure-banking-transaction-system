/*
 * Line 1: History component displaying full audit log of banking transactions and risk metrics.
 * Line 2: Loads complete transaction history with risk levels, auth methods, and status results.
 * Line 3: Provides administrative and user auditability for risk-based transaction security.
 */

import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';
import { ApiService } from '../../services/api.service';

@Component({
  selector: 'app-history',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './history.component.html',
  styleUrls: ['./history.component.css']
})
export class HistoryComponent implements OnInit {
  private api = inject(ApiService);

  transactions: any[] = [];
  isLoading = true;

  ngOnInit(): void {
    this.api.getTransactions().subscribe({
      next: (res) => {
        this.transactions = res;
        this.isLoading = false;
      },
      error: () => {
        this.isLoading = false;
      }
    });
  }
}
