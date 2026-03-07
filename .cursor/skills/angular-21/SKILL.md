---
name: angular-21
description: Write Angular 21 code following modern idioms: standalone components, signals, inject(), control flow (@if/@for/@switch), typed reactive forms, and Angular Router. Use when creating or editing Angular components, services, directives, pipes, guards, or routing configuration in an Angular 21 project.
---

# Angular 21 Coding Standards

## Component fundamentals

Always standalone, always `ChangeDetectionStrategy.OnPush`:

```typescript
@Component({
  selector: 'app-foo',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './foo.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class FooComponent { }
```

## State with Signals (preferred over class properties)

```typescript
readonly count = signal(0);
readonly doubled = computed(() => this.count() * 2);

increment(): void {
  this.count.update(v => v + 1);
}
```

Use `signal()` for all mutable state inside components.  
Use `computed()` for derived values.  
Use `effect()` for side-effects that depend on signals (prefer inside constructor).

## Dependency injection – use `inject()`, not constructor params

```typescript
// Good
private readonly router = inject(Router);
private readonly http = inject(HttpClient);

// Avoid in Angular 21 (still works but not idiomatic)
constructor(private router: Router) {}
```

## Template control flow (Angular 17+ / v21)

Use built-in control flow; do NOT use `*ngIf`, `*ngFor`, `*ngSwitch`:

```html
@if (isLoading()) {
  <app-spinner />
} @else if (error(); as err) {
  <p class="error">{{ err }}</p>
} @else {
  <ul>
    @for (item of items(); track item.id) {
      <li>{{ item.name }}</li>
    }
  </ul>
}

@switch (status()) {
  @case ('active') { <span>Active</span> }
  @case ('inactive') { <span>Inactive</span> }
  @default { <span>Unknown</span> }
}
```

## Services

```typescript
@Injectable({ providedIn: 'root' })
export class DataService {
  private readonly http = inject(HttpClient);
  private readonly baseUrl = 'http://localhost:8000';

  getData(): Observable<MyModel[]> {
    return this.http.get<MyModel[]>(`${this.baseUrl}/api/data`);
  }
}
```

## Reactive Forms (typed)

```typescript
form = new FormGroup({
  name: new FormControl('', { nonNullable: true, validators: [Validators.required] }),
  age: new FormControl<number | null>(null),
});

submit(): void {
  if (this.form.valid) {
    const { name, age } = this.form.getRawValue();
  }
}
```

Always use `nonNullable: true` on fields that should never be null.

## Router – modern API

```typescript
// app.config.ts
export const appConfig: ApplicationConfig = {
  providers: [
    provideRouter(routes, withComponentInputBinding()),
    provideHttpClient(),
  ],
};

// routes
export const routes: Routes = [
  {
    path: 'kids-plan',
    loadComponent: () =>
      import('./pages/kids-plan/kids-plan.component').then(m => m.KidsPlanComponent),
  },
];
```

Use `loadComponent` for lazy loading. Use `provideRouter` not `RouterModule.forRoot`.

## HTTP with `provideHttpClient`

```typescript
// In app.config.ts
providers: [provideHttpClient(withInterceptorsFromDi())]
```

Return `Observable` from services; subscribe in components or use `AsyncPipe` in templates.

## Key rules

- No `NgModule` unless integrating with a legacy lib that requires it.
- No constructor injection — always `inject()`.
- No `*ngIf`/`*ngFor`/`*ngSwitch` — always `@if`/`@for`/`@switch`.
- Signals for all local state; emit via `output()` instead of `EventEmitter` when possible.
- `trackBy` equivalent in `@for` is the `track` expression — always include it.
- Avoid `any`; use typed interfaces for API payloads.
- `async` pipe is acceptable but signals + `computed` are preferred for new code.
- SCSS: use BEM naming convention (`.block__element--modifier`).

## File naming convention

```
feature/
├── feature.component.ts
├── feature.component.html
├── feature.component.scss
└── feature.service.ts       # only if feature-scoped
```

Shared models: `src/app/models/*.model.ts`  
Shared services: `src/app/core/services/*.service.ts`
