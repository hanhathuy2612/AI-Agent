import { ChangeDetectionStrategy, Component, input } from '@angular/core';

/**
 * Reusable form field wrapper: label, optional hint/error, projects control.
 * Uses global classes from shared/styles (_form-fields.scss).
 */
@Component({
  selector: 'app-form-field',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="form-field" [class.form-field--error]="showError()">
      @if (label(); as lbl) {
        <label [for]="forId()" class="form-field__label">
          {{ lbl }}
          @if (required()) {
            <span class="form-field__required" aria-hidden="true">*</span>
          }
          @if (optional()) {
            <span class="form-field__optional">tuỳ chọn</span>
          }
        </label>
      }
      <div class="form-field__control-wrapper">
        <ng-content />
      </div>
      @if (hint() && !showError()) {
        <span class="form-field__hint">{{ hint() }}</span>
      }
      @if (showError() && errorText()) {
        <span class="form-field__error" role="alert">{{ errorText() }}</span>
      }
    </div>
  `,
  styles: [
    `
      :host {
        display: block;
      }
    `,
  ],
})
export class FormFieldComponent {
  /** Label text above the control */
  label = input<string>('');
  /** id for the control (for label[for]) */
  forId = input<string>('');
  /** Hint text below the control */
  hint = input<string>('');
  /** Whether to show error state and errorText */
  showError = input<boolean>(false);
  /** Error message when showError is true */
  errorText = input<string>('');
  /** Show required asterisk */
  required = input<boolean>(false);
  /** Show "tuỳ chọn" after label */
  optional = input<boolean>(false);
}
