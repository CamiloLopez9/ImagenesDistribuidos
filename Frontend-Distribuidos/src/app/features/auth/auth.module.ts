import { NgModule } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';
import { LoginComponent } from './pages/login/login.component';
import { RegisterComponent } from './pages/register/register.component';

@NgModule({
  // ❌ No más declarations, porque los componentes son standalone
  imports: [
    CommonModule,
    RouterModule,
    LoginComponent,     // ✅ Importar componentes standalone
    RegisterComponent   // ✅ Importar componentes standalone
  ]
})
export class AuthModule {}
