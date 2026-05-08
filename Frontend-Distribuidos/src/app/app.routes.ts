// src/app/app.routes.ts
import { Routes } from '@angular/router';

export const routes: Routes = [
  { path: '', redirectTo: '/login', pathMatch: 'full' },
  { 
    path: 'login', 
    loadComponent: () => import('./features/auth/pages/login/login.component').then(m => m.LoginComponent) 
  },
  { 
    path: 'register', 
    loadComponent: () => import('./features/auth/pages/register/register.component').then(m => m.RegisterComponent) 
  },
  { 
    path: 'dashboard', 
    loadComponent: () => import('./features/dashboard/dashboard.component').then(m => m.DashboardComponent) 
  },
  { 
    path: 'image-processing/upload', 
    loadComponent: () => import('./features/image-processing/image-upload/image-upload.component').then(m => m.ImageUploadComponent) 
  },
  { 
    path: 'image-processing/transformation-config', 
    loadComponent: () => import('./features/image-processing/transformation-config/transformation-config.component').then(m => m.TransformationConfigComponent) 
  },
  { 
    path: 'image-processing/results', 
    loadComponent: () => import('./features/image-processing/results/results.component').then(m => m.ResultsComponent) 
  },
  { path: '**', redirectTo: '/login' }
];