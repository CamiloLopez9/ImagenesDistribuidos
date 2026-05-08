import { Component } from '@angular/core';
import { FormBuilder, FormGroup, Validators, ReactiveFormsModule } from '@angular/forms';
import { CommonModule } from '@angular/common';
import { Router, RouterLink } from '@angular/router';
import { AuthService } from '../../../../core/services/auth.service';
import { ToastService } from '../../../../core/services/toast.service';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterLink],
  templateUrl: './login.component.html',
  styleUrls: ['./login.component.scss']
})
export class LoginComponent {
  loginForm: FormGroup;
  errorMessage: string | null = null;
  loading = false;

  constructor(
    private fb: FormBuilder,
    private authService: AuthService,
    private router: Router,
    private toast: ToastService
  ) {
    this.loginForm = this.fb.group({
      usuario: ['', Validators.required],
      password: ['', Validators.required],
    });
  }

  onSubmit(): void {
    if (this.loginForm.invalid) return;

    this.loading = true;
    this.errorMessage = null;
    const { usuario, password } = this.loginForm.value;

    this.authService.login(usuario, password).subscribe({
      next: (res: { valido: boolean }) => {
        this.loading = false;
        if (res.valido) {
          this.toast.success('Bienvenido, ' + usuario);
          this.router.navigate(['/dashboard']);
        } else {
          this.errorMessage = 'Credenciales inválidas. Verifica tu usuario y contraseña.';
        }
      },
      error: (err) => {
        this.loading = false;
        console.error('Error en login:', err);
        const status = err?.status;
        if (status === 401) {
          this.errorMessage = 'Credenciales inválidas.';
        } else if (status === 0 || status >= 500) {
          this.errorMessage = 'El servidor no está disponible. Inténtalo más tarde.';
        } else {
          this.errorMessage = 'Ocurrió un error durante el login. Inténtalo de nuevo.';
        }
      }
    });
  }
}