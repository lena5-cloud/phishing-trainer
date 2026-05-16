from flask import Flask, render_template, request, redirect, url_for, session
from collections import Counter
import random

from questions import questions

app = Flask(__name__)
app.secret_key = "secret_key"

CATEGORY_LABELS = {
    "email": "Электронная почта",
    "sms": "SMS",
    "telegram": "Telegram",
    "whatsapp": "WhatsApp",
    "push": "Push-уведомления",
    "messenger": "Мессенджер",
}

CATEGORY_ADVICE = {
    "email": "Проверяйте адрес отправителя, домен и вложения. Не переходите по ссылкам из письма, если не уверены в источнике.",
    "sms": "Не переходите по ссылкам из SMS и не сообщайте коды подтверждения. Проверяйте номер отправителя и официальный канал связи.",
    "telegram": "Проверяйте профиль отправителя внутри приложения и не передавайте коды из SMS, даже если пишет «поддержка».",
    "whatsapp": "Перепроверьте личность через старый номер или другой канал. Не переводите деньги и не переходите по подозрительным ссылкам.",
    "push": "Открывайте приложение вручную, а не по ссылке из уведомления. Сверяйте, действительно ли это системное сообщение.",
    "messenger": "Проверяйте уведомление через официальный сервис. Не сообщайте личные данные и не переходите по сомнительным ссылкам.",
}

SIGNAL_ADVICE = {
    "Поддельный домен": "Сверяйте адрес сайта вручную. Если домен отличается от официального, не переходите по ссылке.",
    "Срочность": "Не поддавайтесь давлению времени. Срочность — типичный приём мошенников.",
    "Запрос данных": "Никогда не вводите логины, пароли, CVV и коды подтверждения по просьбе из сообщения.",
    "Неожиданная оплата": "Проверяйте оплату только через официальный сайт или приложение, а не через случайную ссылку.",
    "Подтверждение входа": "Откройте приложение вручную и проверьте активные сеансы внутри аккаунта.",
    "Слишком высокая прибыль": "Обещания гарантированной сверхприбыли — очень частый признак мошенничества.",
    "Известный бренд": "Известный бренд сам по себе не гарантирует подлинность сообщения. Проверяйте домен и канал связи.",
    "Подозрительное вложение": "Не открывайте вложения от неожиданных отправителей. Особенно осторожно с архивами и исполняемыми файлами.",
    "Оплата через вложение": "Проверяйте счёт через личный кабинет на официальном сайте, а не через вложение в письме.",
    "Неизвестный номер": "Если номер незнакомый, проверьте личность человека другим способом.",
    "Просьба перевести деньги": "Не переводите деньги по просьбе из мессенджера без подтверждения личности.",
    "Угроза блокировки": "Угрозы блокировки — частый способ надавить на пользователя. Проверяйте сообщение в официальном приложении.",
    "Файл .apk": "APK-файлы от незнакомцев опасны. Устанавливайте приложения только из официальных магазинов.",
    "Игровой крючок": "Любопытство и страх часто используют для того, чтобы заставить открыть вредоносный файл.",
    "Угроза удаления": "Проверяйте подобные уведомления только через официальный сервис. Не переходите по ссылкам из письма.",
    "Запугивание": "Не поддавайтесь страху. Проверяйте проблему через свой антивирус или официальный сайт, а не по ссылке из сообщения.",
    "Скачивание программы": "Загружайте ПО только с официальных сайтов разработчиков.",
    "Обычное вложение PDF": "PDF может быть нормальным вложением, но всегда проверяйте отправителя и контекст сообщения.",
    "Известный отправитель": "Даже известный отправитель требует проверки адреса и домена, если письмо кажется неожиданным.",
    "Обычное уведомление безопасности": "Такие уведомления обычно не требуют срочных действий и не просят сообщать данные.",
    "Нет ссылок": "Отсутствие ссылки — хороший признак, но всё равно смотрите на отправителя и контекст.",
    "Нет запросов данных": "Если сообщение не просит пароли, коды или карту, оно чаще всего безопаснее.",
    "Официальный короткий номер": "Коды подтверждения никому не сообщайте, даже если звонят «из банка».",
    "Код подтверждения": "Код подтверждения используется для защиты аккаунта. Сообщать его нельзя.",
    "Обычное системное уведомление": "Системные уведомления лучше открывать только внутри официального приложения.",
    "Обычное уведомление": "Информационное сообщение без угроз и ссылок обычно безопаснее, но всё равно проверяйте контекст.",
    "Официальный сервис": "Проверяйте такие сообщения внутри официального сервиса, а не по ссылке из письма.",
    "Нет угроз": "Отсутствие угроз — хороший признак, но контекст всё равно важен.",
    "Нет подозрительных ссылок": "Безопаснее открывать приложение вручную и не переходить по ссылкам из сообщения.",
    "Ссылка в личном кабинете": "Если ссылка доступна только в личном кабинете, это обычно безопаснее, чем ссылка прямо в письме.",
    "Нет оплаты": "Отсутствие просьбы оплатить что-либо — хороший признак подлинности.",
    "Официальное уведомление о доставке": "Проверяйте статус заказа в официальном приложении, а не по ссылке из письма.",
    "Нет требований": "Если сообщение ничего не требует и не просит вводить данные, это чаще безопасный знак.",
}

ACHIEVEMENTS = [
    {
        "id": "first_correct",
        "icon": "🎯",
        "title": "Первый верный ответ",
        "description": "Вы заметили первый признак фишинга и не попались на уловку.",
    },
    {
        "id": "streak_3",
        "icon": "🔥",
        "title": "Серия из 3",
        "description": "Три правильных ответа подряд. Вы держите фокус.",
    },
    {
        "id": "streak_5",
        "icon": "⚡",
        "title": "Серия из 5",
        "description": "Пять правильных ответов подряд. Уже очень уверенно.",
    },
    {
        "id": "score_10",
        "icon": "🛡️",
        "title": "Защитник аккаунтов",
        "description": "10 верных решений. Вы хорошо анализируете сообщения.",
    },
    {
        "id": "score_15",
        "icon": "🔐",
        "title": "Детектор угроз",
        "description": "15 верных решений. Вы замечаете всё больше признаков обмана.",
    },
    {
        "id": "perfect",
        "icon": "🏆",
        "title": "Безошибочный проход",
        "description": "Вы прошли тренажёр без единой ошибки.",
    },
]

ACHIEVEMENT_MAP = {item["id"]: item for item in ACHIEVEMENTS}
CATEGORY_ORDER = ["email", "sms", "telegram", "whatsapp", "push", "messenger"]


def make_order():
    order = list(range(len(questions)))
    random.shuffle(order)
    return order


def level_text(percent):
    if percent >= 90:
        return (
            "🟢 Отличный уровень цифровой грамотности",
            "Вы уверенно распознаёте признаки фишинга и хорошо понимаете основные методы мошенников.\n"
            "Ваш уровень подготовки позволяет безопаснее использовать интернет и цифровые сервисы.\n"
            "Продолжайте сохранять внимательность и регулярно обновлять знания."
        )
    elif percent >= 70:
        return (
            "🟡 Хороший уровень подготовки",
            "Вы знаете основные признаки фишинговых сообщений, однако некоторые схемы всё ещё могут вызывать затруднения.\n"
            "Рекомендуется внимательнее проверять ссылки, отправителей и вложения.\n"
            "Повторное прохождение тренажёра поможет улучшить результат."
        )
    elif percent >= 50:
        return (
            "🟠 Базовый уровень подготовки",
            "Вы распознаёте только часть признаков фишинга.\n"
            "Некоторые мошеннические сообщения всё ещё могут вводить в заблуждение.\n"
            "Рекомендуется повторно пройти тренажёр и изучить основные правила цифровой безопасности."
        )
    else:
        return (
            "🔴 Низкий уровень цифровой безопасности",
            "Вам пока сложно отличать фишинговые сообщения от безопасных.\n"
            "Это может привести к утечке личных данных, потере доступа к аккаунтам или финансовым потерям.\n"
            "Рекомендуется внимательно изучить признаки фишинга и пройти тренажёр повторно."
        )


def unlock_achievement(unlocked_ids, ach_id):
    if ach_id not in unlocked_ids:
        unlocked_ids.append(ach_id)
        return ACHIEVEMENT_MAP[ach_id]
    return None


@app.route("/")
def home():
    session.clear()
    return render_template("intro.html")


@app.route("/start")
def start():
    session["order"] = make_order()
    session["score"] = 0
    session["current"] = 0
    session["streak"] = 0
    session["best_streak"] = 0
    session["answers"] = []
    session["achievements"] = []
    return redirect(url_for("question"))


@app.route("/question", methods=["GET", "POST"])
def question():
    if "order" not in session:
        return redirect(url_for("home"))

    order = session["order"]
    total = len(order)
    current = session.get("current", 0)

    if current < 0 or current >= total:
        return redirect(url_for("result"))

    q_index = order[current]
    q = questions[q_index]

    channel_label = CATEGORY_LABELS.get(q.get("category", ""), q.get("category", "").title())
    score = session.get("score", 0)
    streak = session.get("streak", 0)
    new_achievements = []
    answered = False
    is_correct = False
    explanation = ""
    user_answer = ""
    next_url = url_for("question")
    finished = False

    if request.method == "POST":
        user_answer = request.form.get("answer", "")

        is_correct = user_answer == q["correct"]

        if is_correct:
            explanation = q["correct_explanation"]
            score += 1
            streak += 1
            session["score"] = score
        else:
            explanation = q["wrong_explanation"]
            streak = 0

        session["streak"] = streak
        session["best_streak"] = max(session.get("best_streak", 0), streak)

        unlocked_ids = session.get("achievements", [])

        if is_correct and score == 1:
            ach = unlock_achievement(unlocked_ids, "first_correct")
            if ach:
                new_achievements.append(ach)

        if streak == 3:
            ach = unlock_achievement(unlocked_ids, "streak_3")
            if ach:
                new_achievements.append(ach)

        if streak == 5:
            ach = unlock_achievement(unlocked_ids, "streak_5")
            if ach:
                new_achievements.append(ach)

        if score == 10:
            ach = unlock_achievement(unlocked_ids, "score_10")
            if ach:
                new_achievements.append(ach)

        if score == 15:
            ach = unlock_achievement(unlocked_ids, "score_15")
            if ach:
                new_achievements.append(ach)

        if score == total:
            ach = unlock_achievement(unlocked_ids, "perfect")
            if ach:
                new_achievements.append(ach)

        session["achievements"] = unlocked_ids

        answers = session.get("answers", [])
        answers.append(
            {
                "q_index": q_index,
                "user_answer": user_answer,
                "is_correct": is_correct,
            }
        )
        session["answers"] = answers

        session["current"] = current + 1
        session.modified = True

        answered = True
        finished = session["current"] >= total
        next_url = url_for("result") if finished else url_for("question")

    return render_template(
        "question.html",
        q=q,
        q_num=current,
        total=total,
        answered=answered,
        is_correct=is_correct,
        explanation=explanation,
        user_answer=user_answer,
        channel_label=channel_label,
        score=session.get("score", 0),
        streak=session.get("streak", 0),
        next_url=next_url,
        finished=finished,
        new_achievements=new_achievements,
    )


@app.route("/result")
def result():
    order = session.get("order", [])
    score = session.get("score", 0)
    total = len(order) if order else len(questions)
    percent = round((score / total) * 100) if total else 0
    mistakes = total - score
    best_streak = session.get("best_streak", 0)

    level, description = level_text(percent)

    achievements_ids = session.get("achievements", [])
    achievements = [
        ACHIEVEMENT_MAP[ach_id]
        for ach_id in achievements_ids
        if ach_id in ACHIEVEMENT_MAP
    ]

    answers = session.get("answers", [])
    review = []
    channel_counter = {}
    signal_counter = Counter()

    for key in CATEGORY_ORDER:
        channel_counter[key] = {"correct": 0, "total": 0}

    for i, a in enumerate(answers):
        q = questions[a["q_index"]]
        category = q.get("category", "")
        if category not in channel_counter:
            channel_counter[category] = {"correct": 0, "total": 0}

        channel_counter[category]["total"] += 1
        if a["is_correct"]:
            channel_counter[category]["correct"] += 1
        else:
            for signal in q.get("signals", []):
                signal_counter[signal] += 1

        review.append(
            {
                "number": i + 1,
                "text": q["text"],
                "user_answer": a["user_answer"],
                "correct_answer": q["correct"],
                "is_correct": a["is_correct"],
                "explanation": q["correct_explanation"]
                if a["is_correct"]
                else q["wrong_explanation"],
                "signals": q.get("signals", []),
                "channel_label": CATEGORY_LABELS.get(category, category.title()),
            }
        )

    channel_stats = []
    for key in CATEGORY_ORDER:
        data = channel_counter.get(key, {"correct": 0, "total": 0})
        if data["total"] == 0:
            continue

        percent_by_channel = round((data["correct"] / data["total"]) * 100)
        if percent_by_channel >= 90:
            tone = "excellent"
        elif percent_by_channel >= 70:
            tone = "good"
        elif percent_by_channel >= 50:
            tone = "mid"
        else:
            tone = "bad"

        channel_stats.append(
            {
                "key": key,
                "label": CATEGORY_LABELS.get(key, key.title()),
                "correct": data["correct"],
                "total": data["total"],
                "percent": percent_by_channel,
                "tone": tone,
                "advice": CATEGORY_ADVICE.get(key, ""),
            }
        )

    weak_channels = sorted(
        channel_stats,
        key=lambda item: (item["percent"], item["total"])
    )[:3]

    recommendations = [
        {
            "title": item["label"],
            "text": item["advice"],
            "percent": item["percent"],
        }
        for item in weak_channels
    ]

    weak_signals = [
        {
            "name": signal,
            "count": count,
            "advice": SIGNAL_ADVICE.get(signal, ""),
        }
        for signal, count in signal_counter.most_common(6)
    ]

    return render_template(
        "result.html",
        score=score,
        total=total,
        percent=percent,
        level=level,
        description=description,
        mistakes=mistakes,
        best_streak=best_streak,
        review=review,
        channel_stats=channel_stats,
        weak_signals=weak_signals,
        recommendations=recommendations,
        achievements=achievements,
    )


if __name__ == "__main__":
    app.run(debug=True)