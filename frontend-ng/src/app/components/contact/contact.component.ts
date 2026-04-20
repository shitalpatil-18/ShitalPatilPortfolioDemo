import { Component, inject, signal } from '@angular/core';
import { ReactiveFormsModule, FormBuilder, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { HttpClient, HttpHeaders } from '@angular/common/http';

const FORMSPREE_URL = 'https://formspree.io/f/xdayzpoe';

@Component({
  selector: 'app-contact',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './contact.component.html',
  styleUrl: './contact.component.scss'
})
export class ContactComponent {
  private fb   = new FormBuilder();
  private http = inject(HttpClient);

  form = this.fb.group({
    firstName: ['', Validators.required],
    lastName:  [''],
    email:     ['', [Validators.required, Validators.email]],
    subject:   ['', Validators.required],
    message:   ['', Validators.required],
  });

  submitted    = signal(false);
  isSubmitting = signal(false);
  errorMsg     = signal('');

  reset(): void {
    this.submitted.set(false);
    this.isSubmitting.set(false);
    this.errorMsg.set('');
    this.form.reset();
  }

  onSubmit(): void {
    this.errorMsg.set('');
    if (this.form.invalid) {
      this.errorMsg.set(this.getFirstError());
      return;
    }

    const v = this.form.value;
    const body = {
      email:   v.email,
      name:    `${v.firstName} ${v.lastName ?? ''}`.trim(),
      subject: v.subject,
      message: v.message,
    };

    this.isSubmitting.set(true);
    this.http
      .post(FORMSPREE_URL, body, {
        headers: new HttpHeaders({ Accept: 'application/json' }),
      })
      .subscribe({
        next:  () => { this.submitted.set(true); },
        error: (err) => {
          const errors = err?.error?.errors;
          this.errorMsg.set(errors?.length
            ? errors.map((e: { message: string }) => e.message).join(' ')
            : 'Something went wrong. Please try again.');
          this.isSubmitting.set(false);
        },
      });
  }

  private getFirstError(): string {
    const c = this.form.controls;
    if (c['firstName'].invalid) return 'First name is required.';
    if (c['email'].invalid)     return 'A valid email address is required.';
    if (c['subject'].invalid)   return 'Subject is required.';
    if (c['message'].invalid)   return 'Message is required.';
    return 'Please fill in all required fields.';
  }
}
