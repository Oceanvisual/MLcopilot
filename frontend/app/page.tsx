"use client";

import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const AGENT_TIMEOUT_MS = 5 * 60 * 1000; // 5 минут максимум на работу агента

export default function Home() {
  const router = useRouter();
  const fileRef = useRef<HTMLInputElement>(null);
  const abortRef = useRef<AbortController | null>(null);

  const [task, setTask] = useState(
    "Загрузи датасет, обучи RandomForestClassifier, выведи accuracy и feature importance."
  );
  const [datasetPath, setDatasetPath] = useState("app/data/credit_scoring_sample.csv");
  const [uploadedName, setUploadedName] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [loading, setLoading] = useState(false);

  async function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch(`${API_URL}/api/upload-dataset`, {
        method: "POST",
        body: form,
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        alert(err.detail ?? "Ошибка загрузки файла");
        return;
      }
      const data = await res.json();
      setDatasetPath(data.dataset_path);
      setUploadedName(data.filename);
    } catch {
      alert("Не удалось загрузить файл. Проверь, что backend запущен на :8000");
    } finally {
      setUploading(false);
    }
  }

  async function handleSubmit() {
    if (!task.trim() || !datasetPath.trim()) return;
    setLoading(true);

    const controller = new AbortController();
    abortRef.current = controller;
    const timeoutId = setTimeout(() => controller.abort(), AGENT_TIMEOUT_MS);

    try {
      const res = await fetch(`${API_URL}/api/run-copilot`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ task, dataset_path: datasetPath }),
        signal: controller.signal,
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        alert(err.detail ?? `Ошибка сервера: ${res.status}`);
        return;
      }
      const data = await res.json();
      sessionStorage.setItem("copilot_result", JSON.stringify(data));
      router.push("/result");
    } catch (err) {
      if (err instanceof Error && err.name === "AbortError") {
        alert("Запрос отменён или превышен таймаут (5 минут).");
      } else {
        alert("Ошибка соединения с сервером. Убедись, что backend запущен на :8000");
      }
    } finally {
      clearTimeout(timeoutId);
      setLoading(false);
      abortRef.current = null;
    }
  }

  function handleCancel() {
    abortRef.current?.abort();
  }

  return (
    <main className="min-h-screen bg-zinc-950 text-zinc-100 flex flex-col items-center justify-center p-6">
      <div className="w-full max-w-2xl space-y-6">
        {/* Header */}
        <div className="text-center space-y-1">
          <h1 className="text-2xl font-semibold tracking-tight">
            Autonomous ML Copilot
          </h1>
          <p className="text-sm text-zinc-400">
            Опиши задачу — агент напишет и выполнит код сам
          </p>
        </div>

        {/* Form card */}
        <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-6 space-y-4">
          {/* Task */}
          <div className="space-y-2">
            <label className="text-sm font-medium text-zinc-300">
              Задача для агента
            </label>
            <Textarea
              value={task}
              onChange={(e) => setTask(e.target.value)}
              placeholder="Загрузи датасет, обучи модель, выведи метрики..."
              className="min-h-[100px] resize-none bg-zinc-800 border-zinc-700 text-zinc-100 placeholder:text-zinc-500 focus-visible:ring-zinc-600"
            />
          </div>

          {/* File upload */}
          <div className="space-y-2">
            <label className="text-sm font-medium text-zinc-300">
              Датасет (CSV)
            </label>
            <div
              onClick={() => fileRef.current?.click()}
              className="flex items-center gap-3 rounded-lg border border-dashed border-zinc-700 bg-zinc-800 px-4 py-3 cursor-pointer hover:border-zinc-500 transition-colors"
            >
              <span className="text-zinc-400 text-lg">📂</span>
              <div className="flex-1 min-w-0">
                {uploadedName ? (
                  <p className="text-sm text-emerald-400 truncate">
                    ✓ {uploadedName}
                  </p>
                ) : (
                  <p className="text-sm text-zinc-400">
                    {uploading
                      ? "Загружаю..."
                      : "Нажми чтобы выбрать CSV-файл"}
                  </p>
                )}
                <p className="text-xs text-zinc-600 truncate mt-0.5">
                  {datasetPath}
                </p>
              </div>
              <span className="text-xs text-zinc-500 shrink-0">
                {uploading ? "..." : "Изменить"}
              </span>
            </div>
            <input
              ref={fileRef}
              type="file"
              accept=".csv"
              className="hidden"
              onChange={handleFileChange}
            />
          </div>

          <div className="flex gap-2">
            <Button
              onClick={handleSubmit}
              disabled={loading || uploading || !task.trim() || !datasetPath.trim()}
              className="flex-1 bg-indigo-600 hover:bg-indigo-700 text-white disabled:opacity-50"
            >
              {loading ? "Агент работает..." : "▶ Запустить агента"}
            </Button>
            {loading && (
              <Button
                onClick={handleCancel}
                variant="outline"
                className="border-zinc-700 text-zinc-300 hover:bg-zinc-800 hover:text-zinc-100"
              >
                Отмена
              </Button>
            )}
          </div>
        </div>
      </div>
    </main>
  );
}
