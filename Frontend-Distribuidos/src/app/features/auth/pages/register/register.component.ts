import { Component } from '@angular/core';
import { FormBuilder, FormGroup, Validators, ReactiveFormsModule } from '@angular/forms';
import { CommonModule } from '@angular/common';
import { Router, RouterLink } from '@angular/router';
import { AuthService } from '../../../../core/services/auth.service';
import { ToastService } from '../../../../core/services/toast.service';

@Component({
  selector: 'app-register',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterLink],
  templateUrl: './register.component.html',
  styleUrls: ['./register.component.scss']
})
export class RegisterComponent {
  registerForm: FormGroup;
  errorMessage: string | null = null;
  loading = false;

  constructor(
    private fb: FormBuilder,
    private authService: AuthService,
    private router: Router,
    private toast: ToastService
  ) {
    this.registerForm = this.fb.group({
      username: ['', Validators.required],
      email: ['', [Validators.required, Validators.email]],
      password: ['', [Validators.required, Validators.minLength(6)]],
      confirmPassword: ['', Validators.required],
    });
  }

  onSubmit(): void {
    if (this.registerForm.invalid) return;

    const { username, email, password, confirmPassword } = this.registerForm.value;

    if (password !== confirmPassword) {
      this.errorMessage = 'Las contraseñas no coinciden.';
      return;
    }

    this.loading = true;
    this.errorMessage = null;

    this.authService.register(username, email, password).subscribe({
      next: (res: { resultado: string }) => {
        this.loading = false;
        if (res.resultado?.includes('Usuario creado')) {
          this.toast.success('Cuenta creada exitosamente. ¡Bienvenido!');
          this.router.navigate(['/dashboard']);
        } else {
          this.errorMessage = res.resultado ?? 'No se pudo crear la cuenta.';
        }
      },
      error: (err) => {
        this.loading = false;
        const status = err?.status;
        if (status === 409) {
          this.errorMessage = 'El usuario o correo ya existe.';
        } else if (status === 0 || status >= 500) {
          this.errorMessage = 'El servidor no está disponible. Inténtalo más tarde.';
        } else {
          this.errorMessage = 'Error al conectar con el servidor.';
        }
      }
    });
  }
}