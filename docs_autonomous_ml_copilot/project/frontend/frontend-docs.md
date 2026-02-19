# Frontend: Autonomous ML Copilot

> **Статус: TBD** — фронтенд не реализован. Документ фиксирует запланированный стек и структуру для будущей разработки.

## Запланированный стек

| Слой | Технология |
|---|---|
| Фреймворк | Next.js 14+ (App Router) |
| Стилизация | Tailwind CSS |
| UI-компоненты | shadcn/ui |
| Иконки | lucide-react |
| HTTP-клиент | fetch / axios |
| Стриминг | EventSource API (SSE) |
| Dev-порт | 3000 |

## Инициализация (когда дойдёт до реализации)

```bash
npx create-next-app@latest ml-copilot-ui --typescript --tailwind --app
cd ml-copilot-ui
npx shadcn@latest init
```

## Планируемая структура

```
ml-copilot-ui/
├── app/
│   ├── page.tsx               # Главная — форма запуска агента
│   ├── result/
│   │   └── page.tsx           # Результат выполнения (код + логи)
│   └── layout.tsx
├── components/
│   ├── TaskForm.tsx            # Форма: task + dataset_path
│   ├── CodeViewer.tsx          # Подсветка синтаксиса кода
│   ├── LogStream.tsx           # Live-логи через SSE
│   └── ResultCard.tsx          # Итоговая карточка (success/fail)
└── lib/
    └── api.ts                  # Запросы к backend (:8000)
```

## Планируемые страницы

### / (Главная)
- Форма с двумя полями: `task` (textarea) и `dataset_path` (input)
- Кнопка "Запустить агента"
- POST `http://localhost:8000/api/run-copilot`

### /result (Результат)
- Блок с финальным кодом (подсветка синтаксиса)
- Логи выполнения
- Бейджи: iterations, success/fail

## Интеграция с Backend

```typescript
// lib/api.ts
const BASE = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000';

export async function runCopilot(task: string, datasetPath: string) {
  const res = await fetch(`${BASE}/api/run-copilot`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ task, dataset_path: datasetPath }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}
```

## SSE-стриминг (v2)

Когда будет реализован эндпоинт `GET /api/run-copilot/stream`:

```typescript
const es = new EventSource(`${BASE}/api/run-copilot/stream?task=...`);
es.onmessage = (e) => {
  const event = JSON.parse(e.data);
  // { type: 'node_start' | 'code_generated' | 'execution_result' | 'done', payload: ... }
};
```

## Переменные окружения

```env
# ml-copilot-ui/.env.local
NEXT_PUBLIC_API_URL=http://localhost:8000
```
