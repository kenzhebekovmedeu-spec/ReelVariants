# Lucid voice-only demonstration

The script is original, written for ReelVariants: «Одна озвучка может стать целым роликом. Сначала выделяем смысловые фразы. Если речь о вопросе, появляется сообщение. Для важной идеи — объёмный предмет. Цвет выделяет главное, а титры идут за речью. На таймлайне всё становится одной историей.» The recording is locally synthesized Russian narration (Microsoft Irina Desktop); no external footage, private recording, soundtrack, or scraped reference art. Actual word timestamps were obtained with local Whisper and corrected to the known original spoken text. All seven visual scenes are original native Lucid templates. No music is included. To reproduce the demonstration from only its voiceover and reviewed plan:

```sh
uv run --no-project --with pillow python reelvariants/scripts/voiceover.py render examples/lucid-demo/plan.json --out demo/lucid --art-width 540
```
For other voices, the agent normally prepares its own reviewed transcript and scene plan.
