import { Component, OnInit, OnDestroy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Subscription } from 'rxjs';
import { Toast, ToastService } from '../../core/services/toast.service';

@Component({
  selector: 'app-toast',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="fixed top-4 right-4 z-50 flex flex-col gap-3 w-80 pointer-events-none">
      @for (toast of toasts; track toast.id) {
        <div
          class="flex items-start gap-3 p-4 rounded-xl shadow-2xl border pointer-events-auto animate-slide-in"
          [ngClass]="getClasses(toast.type)"
        >
          <span class="text-lg leading-none mt-0.5">{{ getIcon(toast.type) }}</span>
          <p class="flex-1 text-sm font-medium leading-snug">{{ toast.message }}</p>
          <button
            class="text-current opacity-60 hover:opacity-100 transition-opacity leading-none text-base font-bold"
            (click)="dismiss(toast.id)"
          >✕</button>
        </div>
      }
    </div>
  `,
})
export class ToastComponent implements OnInit, OnDestroy {
  toasts: Toast[] = [];
  private sub!: Subscription;

  constructor(private toastService: ToastService) {}

  ngOnInit() {
    this.sub = this.toastService.toasts$.subscribe(t => (this.toasts = t));
  }

  ngOnDestroy() {
    this.sub.unsubscribe();
  }

  dismiss(id: number) { this.toastService.dismiss(id); }

  getClasses(type: string): string {
    const map: Record<string, string> = {
      success: 'bg-emerald-600 border-emerald-500 text-white',
      error:   'bg-red-600 border-red-500 text-white',
      warning: 'bg-amber-500 border-amber-400 text-white',
      info:    'bg-brand-600 border-brand-500 text-white',
    };
    return map[type] ?? map['info'];
  }

  getIcon(type: string): string {
    const map: Record<string, string> = {
      success: '✓', error: '✕', warning: '⚠', info: 'ℹ',
    };
    return map[type] ?? 'ℹ';
  }
}
