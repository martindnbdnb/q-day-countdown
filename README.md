# Q-Day Countdown (q-day.cz)

Automatizovaný AI agent, který každý den sleduje pokroky v oblasti kvantových počítačů, korekce chyb (CRQC) a logických qubitů a aktualizuje odhadované datum Q-Day.

🌐 **Živý odpočet:** [https://q-day.cz](https://q-day.cz)

## Jak to funguje
- Každý den ráno agent přes GitHub Actions projde nové studie na arXiv (`quant-ph`) a technologické zprávy přes Tavily API.
- Model Gemini vyhodnotí, zda došlo k ověřenému průlomu, a aktualizuje soubor `data.json`.
