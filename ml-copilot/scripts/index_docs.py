"""
Одноразовый скрипт индексации документации в Chroma.
Запуск: python scripts/index_docs.py  (из папки ml-copilot/)
"""
from pathlib import Path
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_core.documents import Document

CHROMA_DIR = str(Path(__file__).parent.parent / "chroma_db")

DOCS = [
    # ── pandas ────────────────────────────────────────────────────────────────
    Document(
        page_content=(
            "pandas.read_csv(filepath, sep=',', header=0, index_col=None, usecols=None, "
            "dtype=None, na_values=None, encoding='utf-8')\n"
            "Пример: df = pd.read_csv('data.csv')\n"
            "Пример с типами: df = pd.read_csv('data.csv', dtype={'age': int, 'income': float})"
        ),
        metadata={"library": "pandas", "function": "read_csv"},
    ),
    Document(
        page_content=(
            "DataFrame.describe() — сводная статистика числовых столбцов (count, mean, std, min, 25%, 50%, 75%, max).\n"
            "Пример: print(df.describe())\n"
            "DataFrame.info() — типы данных и количество ненулевых значений.\n"
            "DataFrame.head(n) / DataFrame.tail(n) — первые/последние n строк (по умолчанию 5)."
        ),
        metadata={"library": "pandas", "function": "describe/info/head"},
    ),
    Document(
        page_content=(
            "DataFrame.groupby(by, as_index=True).agg({'col': 'mean'}) — группировка и агрегация.\n"
            "Пример: result = df.groupby('category')['value'].mean()\n"
            "Пример: result = df.groupby('city').agg({'salary': 'mean', 'age': 'median'})"
        ),
        metadata={"library": "pandas", "function": "groupby"},
    ),
    Document(
        page_content=(
            "pandas.get_dummies(df, columns=['col1', 'col2'], drop_first=True) — one-hot encoding категориальных признаков.\n"
            "DataFrame.fillna(value) — заполнение NaN. Пример: df.fillna(df.mean())\n"
            "DataFrame.dropna(subset=['col']) — удаление строк с NaN в указанных столбцах."
        ),
        metadata={"library": "pandas", "function": "get_dummies/fillna/dropna"},
    ),
    Document(
        page_content=(
            "DataFrame.merge(right, on='key', how='inner') — JOIN двух датафреймов.\n"
            "how: 'inner', 'left', 'right', 'outer'\n"
            "Пример: merged = df1.merge(df2, on='client_id', how='left')"
        ),
        metadata={"library": "pandas", "function": "merge"},
    ),
    # ── scikit-learn ───────────────────────────────────────────────────────────
    Document(
        page_content=(
            "sklearn.model_selection.train_test_split(X, y, test_size=0.2, random_state=42)\n"
            "Возвращает X_train, X_test, y_train, y_test.\n"
            "Пример:\n"
            "from sklearn.model_selection import train_test_split\n"
            "X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)"
        ),
        metadata={"library": "scikit-learn", "function": "train_test_split"},
    ),
    Document(
        page_content=(
            "sklearn.ensemble.RandomForestClassifier(n_estimators=100, max_depth=None, random_state=42)\n"
            "Методы: fit(X_train, y_train), predict(X_test), predict_proba(X_test)\n"
            "Атрибут feature_importances_ — важность признаков (array).\n"
            "Пример:\n"
            "from sklearn.ensemble import RandomForestClassifier\n"
            "model = RandomForestClassifier(n_estimators=100, random_state=42)\n"
            "model.fit(X_train, y_train)\n"
            "y_pred = model.predict(X_test)\n"
            "importances = model.feature_importances_"
        ),
        metadata={"library": "scikit-learn", "function": "RandomForestClassifier"},
    ),
    Document(
        page_content=(
            "sklearn.ensemble.GradientBoostingClassifier(n_estimators=100, learning_rate=0.1, max_depth=3)\n"
            "sklearn.ensemble.RandomForestRegressor — для регрессии.\n"
            "sklearn.linear_model.LogisticRegression(C=1.0, max_iter=1000)\n"
            "sklearn.linear_model.LinearRegression() — линейная регрессия."
        ),
        metadata={"library": "scikit-learn", "function": "models"},
    ),
    Document(
        page_content=(
            "sklearn.metrics:\n"
            "accuracy_score(y_true, y_pred) — доля верных предсказаний.\n"
            "classification_report(y_true, y_pred) — precision, recall, f1 по классам.\n"
            "confusion_matrix(y_true, y_pred) — матрица ошибок.\n"
            "mean_squared_error(y_true, y_pred) — MSE для регрессии.\n"
            "r2_score(y_true, y_pred) — коэффициент детерминации.\n"
            "Пример:\n"
            "from sklearn.metrics import accuracy_score, classification_report\n"
            "print(f'Accuracy: {accuracy_score(y_test, y_pred):.3f}')\n"
            "print(classification_report(y_test, y_pred))"
        ),
        metadata={"library": "scikit-learn", "function": "metrics"},
    ),
    Document(
        page_content=(
            "sklearn.preprocessing.StandardScaler() — нормализация (z-score).\n"
            "Пример:\n"
            "from sklearn.preprocessing import StandardScaler\n"
            "scaler = StandardScaler()\n"
            "X_train_scaled = scaler.fit_transform(X_train)\n"
            "X_test_scaled = scaler.transform(X_test)\n\n"
            "sklearn.preprocessing.LabelEncoder() — кодирование категориальных меток.\n"
            "sklearn.preprocessing.MinMaxScaler() — нормализация в диапазон [0, 1]."
        ),
        metadata={"library": "scikit-learn", "function": "preprocessing"},
    ),
    Document(
        page_content=(
            "sklearn.pipeline.Pipeline(steps=[('scaler', StandardScaler()), ('clf', RandomForestClassifier())])\n"
            "Методы: fit(X_train, y_train), predict(X_test), score(X_test, y_test)\n"
            "Пример:\n"
            "from sklearn.pipeline import Pipeline\n"
            "from sklearn.preprocessing import StandardScaler\n"
            "from sklearn.ensemble import RandomForestClassifier\n"
            "pipe = Pipeline([('scaler', StandardScaler()), ('clf', RandomForestClassifier(random_state=42))])\n"
            "pipe.fit(X_train, y_train)\n"
            "print(pipe.score(X_test, y_test))"
        ),
        metadata={"library": "scikit-learn", "function": "Pipeline"},
    ),
    Document(
        page_content=(
            "sklearn.model_selection.cross_val_score(estimator, X, y, cv=5, scoring='accuracy')\n"
            "Возвращает массив scores для каждого fold.\n"
            "Пример:\n"
            "from sklearn.model_selection import cross_val_score\n"
            "scores = cross_val_score(model, X, y, cv=5)\n"
            "print(f'CV Accuracy: {scores.mean():.3f} ± {scores.std():.3f}')"
        ),
        metadata={"library": "scikit-learn", "function": "cross_val_score"},
    ),
    # ── matplotlib ────────────────────────────────────────────────────────────
    Document(
        page_content=(
            "matplotlib.pyplot — основной интерфейс для построения графиков.\n"
            "ВАЖНО: всегда используй plt.savefig(), не plt.show() (headless-окружение).\n"
            "Пример базового графика:\n"
            "import matplotlib.pyplot as plt\n"
            "fig, ax = plt.subplots(figsize=(10, 6))\n"
            "ax.bar(feature_names, importances)\n"
            "ax.set_title('Feature Importance')\n"
            "plt.tight_layout()\n"
            "plt.savefig('feature_importance.png', dpi=100)\n"
            "print('График сохранён: feature_importance.png')"
        ),
        metadata={"library": "matplotlib", "function": "pyplot/savefig"},
    ),
    Document(
        page_content=(
            "matplotlib subplots с несколькими графиками:\n"
            "fig, axes = plt.subplots(1, 2, figsize=(14, 5))\n"
            "axes[0].hist(df['column'], bins=30)\n"
            "axes[0].set_title('Distribution')\n"
            "axes[1].scatter(df['x'], df['y'], alpha=0.5)\n"
            "axes[1].set_title('Scatter')\n"
            "plt.tight_layout()\n"
            "plt.savefig('analysis.png')"
        ),
        metadata={"library": "matplotlib", "function": "subplots"},
    ),
]


def main():
    print(f"Индексирую {len(DOCS)} документов в {CHROMA_DIR}...")
    embeddings = HuggingFaceEmbeddings(
        model_name="all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"},
    )
    db = Chroma.from_documents(
        documents=DOCS,
        embedding=embeddings,
        persist_directory=CHROMA_DIR,
    )
    print(f"Готово. Документов в базе: {db._collection.count()}")


if __name__ == "__main__":
    main()
