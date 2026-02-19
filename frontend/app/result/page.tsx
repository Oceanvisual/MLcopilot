"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface CopilotResult {
  final_code: string;
  execution_result: string;
  iterations: number;
  success: boolean;
}

export default function ResultPage() {
  const router = useRouter();
  const [result, setResult] = useState<CopilotResult | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    const stored = sessionStorage.getItem("copilot_result");
    if (!stored) {
      router.push("/");
      return;
    }
    try {
      setResult(JSON.parse(stored));
    } catch {
      // Невалидный JSON в sessionStorage (например, ручная правка через DevTools)
      sessionStorage.removeItem("copilot_result");
      router.push("/");
    }
  }, [router]);

  function copyCode() {
    if (!result) return;
    navigator.clipboard.writeText(result.final_code);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  if (!result) return null;

  return (
    <main className="min-h-screen bg-zinc-950 text-zinc-100 p-6">
      <div className="max-w-4xl mx-auto space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between">
          <h1 className="text-xl font-semibold tracking-tight">
            Autonomous ML Copilot
          </h1>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => router.push("/")}
            className="text-zinc-400 hover:text-zinc-100"
          >
            ← Назад
          </Button>
        </div>

        {/* Status badges */}
        <div className="flex gap-3 flex-wrap">
          <Badge
            className={
              result.success
                ? "bg-emerald-900 text-emerald-300 border-emerald-700"
                : "bg-red-900 text-red-300 border-red-700"
            }
          >
            {result.success ? "✅ Успешно" : "❌ Ошибка"}
          </Badge>
          <Badge className="bg-zinc-800 text-zinc-300 border-zinc-700">
            Итераций: {result.iterations}
          </Badge>
        </div>

        {/* Code block */}
        <div className="rounded-xl border border-zinc-800 bg-zinc-900 overflow-hidden">
          <div className="flex items-center justify-between px-4 py-2 border-b border-zinc-800">
            <span className="text-sm font-medium text-zinc-400">
              Финальный код
            </span>
            <Button
              variant="ghost"
              size="sm"
              onClick={copyCode}
              className="text-xs text-zinc-400 hover:text-zinc-100 h-7"
            >
              {copied ? "✓ Скопировано" : "📋 Копировать"}
            </Button>
          </div>
          <pre className="p-4 text-sm text-emerald-300 font-mono overflow-x-auto whitespace-pre-wrap">
            {result.final_code || "— код не получен —"}
          </pre>
        </div>

        {/* Console output */}
        <div className="rounded-xl border border-zinc-800 bg-zinc-900 overflow-hidden">
          <div className="px-4 py-2 border-b border-zinc-800">
            <span className="text-sm font-medium text-zinc-400">
              Вывод консоли
            </span>
          </div>
          <pre className="p-4 text-sm text-zinc-300 font-mono overflow-x-auto whitespace-pre-wrap">
            {result.execution_result || "— вывод пустой —"}
          </pre>
        </div>
      </div>
    </main>
  );
}
