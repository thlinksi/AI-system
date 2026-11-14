import argparse
import json
import time
import urllib.request
from pathlib import Path
TEMPERATURE = 0.3
MAX_TOKENS = 1000
SYSTEM_PROMPT = (Path(__file__).parent / "system_prompt.txt").read_text(encoding="utf-8")

TITLES = ["Фотосинтез", "Закони Ньютона", "HTTP-методи", "Зрізи списків (код)", "ДНК / РНК", "TCP / UDP", "Складність алгоритмів", "Git (англійською)", "Хрещення Русі (дати)", "SQL JOIN (таблиця)"]
QUALITY_NOTES = [
    "Фотосинтез — процес, під час якого рослини перетворюють енергію світла на хімічну. Він відбувається в хлоропластах, що містять хлорофіл. Результат — глюкоза й кисень.",
    "Перший закон Ньютона: тіло зберігає стан спокою або рівномірного прямолінійного руху, доки на нього не діє інша сила. Другий: F = m·a. Третій: сили дії та протидії рівні за модулем і протилежні за напрямом.",
    "HTTP-методи: GET читає ресурс і не змінює дані, POST створює новий ресурс, PUT повністю замінює ресурс, DELETE видаляє його. Метод GET вважається безпечним та ідемпотентним.",
    "Зрізи списків у Python: a[1:4] бере елементи з індексами 1, 2, 3; a[::-1] повертає список у зворотному порядку; a[:2] — перші два елементи. Індекс -1 вказує на останній елемент.",
    "ДНК складається з нуклеотидів чотирьох типів: A, T, G, C. Аденін повʼязується з тиміном, гуанін із цитозином. РНК замість тиміну містить урацил, а замість дезоксирибози — рибозу.",
    "TCP встановлює зʼєднання трьома кроками (SYN, SYN-ACK, ACK) і гарантує доставку та порядок пакетів. UDP не встановлює зʼєднання й нічого не гарантує, зате швидший: його використовують для відео й ігор.",
    "Складність алгоритмів: бінарний пошук працює за O(log n), лінійний пошук — за O(n), сортування злиттям — за O(n log n), а проста бульбашкове сортування — за O(n²).",
    "Git branching: a branch is a movable pointer to a commit. Use 'git switch -c feature' to create and switch to a new branch. 'git merge' joins another branch into the current one.",
    "Хрещення Русі відбулося 988 року за князя Володимира Великого. Після цього християнство стало державною релігією Київської держави, а Київ став центром митрополії.",
    "Типи JOIN у SQL: INNER JOIN повертає лише рядки з збігом в обох таблицях; LEFT JOIN — усі рядки лівої таблиці й збіги з правої (інакше NULL); FULL JOIN — усі рядки обох таблиць.",
]

def ask(args, notes):
    body = json.dumps({
        "model": args.model, "temperature": TEMPERATURE, "max_tokens": MAX_TOKENS,
        "response_format": {"type": "json_object"},
        "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": f'Notes:\n"""\n{notes}\n"""'}],
    }).encode()
    request = urllib.request.Request(f"{args.base_url.rstrip('/')}/chat/completions", data=body,
                                     headers={"Content-Type": "application/json"})
    start = time.perf_counter()
    with urllib.request.urlopen(request, timeout=args.timeout) as response:
        content = json.load(response)["choices"][0]["message"]["content"]
    return content, time.perf_counter() - start

def main():
    parser = argparse.ArgumentParser(description="Перевірка якості на 10 промптах.")
    parser.add_argument("--base-url", default="http://localhost:11434/v1")
    parser.add_argument("--model", required=True)
    parser.add_argument("--tag", required=True, help="мітка запуску: before або after")
    parser.add_argument("--timeout", type=float, default=600)
    args = parser.parse_args()
    results = []
    for number, notes in enumerate(QUALITY_NOTES, 1):
        print(f"Промпт {number}/10 ({TITLES[number - 1]})…", flush=True)
        try:
            content, seconds = ask(args, notes)
            cards, valid = json.loads(content)["cards"], True
        except Exception as error:
            content, seconds, cards, valid = f"ПОМИЛКА: {error}", 0.0, [], False
        results.append({"prompt": number, "title": TITLES[number - 1], "valid_json": valid, "cards": len(cards),
                        "seconds": round(seconds, 1), "response": content})
        print(f"   валідний JSON: {valid}, карток: {len(cards)}, {seconds:.1f} с")
    out_dir = Path(__file__).parent.parent / "demo"
    out_dir.mkdir(exist_ok=True)
    (out_dir / f"quality_{args.tag}.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [f"# Якість: {args.tag} (`{args.model}`)", "",
             "Оцінка: 0 — картки хибні чи вигадані, 1 — прийнятно, є неточності, 2 — добре (лише факти з тексту, зрозумілі питання).", ""]
    for r in results:
        lines += [f"## {r['prompt']}. {r['title']} — валідний JSON: {r['valid_json']}, карток: {r['cards']}, {r['seconds']} с", "",
                  f"> {QUALITY_NOTES[r['prompt'] - 1]}", ""]
        if r["valid_json"]:
            for card in json.loads(r["response"])["cards"]:
                lines.append(f"- **{card['q']}** → {card['a']}")
        else:
            lines.append(r["response"])
        lines += ["", "**Оцінка (0–2):** …", ""]
    (out_dir / f"quality_{args.tag}.md").write_text("\n".join(lines), encoding="utf-8")
    ok = sum(r["valid_json"] for r in results)
    print(f"\nГотово: валідний JSON у {ok} з 10. Відповіді збережено в demo/quality_{args.tag}.md і .json")
    if ok == 0:
        print("УВАГА: жодної відповіді. Перевірте, що Ollama запущено і модель завантажена (ollama list).")

if __name__ == "__main__":
    main()
