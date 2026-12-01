# Лабораторна робота №3
## Опрацювання даних з IoT-сенсорів за допомогою serverless-технологій

### Мета роботи

Побудувати систему для приймання, обробки та збереження даних від IoT-сенсорів із використанням сервісів AWS, черги повідомлень SQS, serverless-функцій Lambda, реляційної бази MySQL та NoSQL-бази DynamoDB.

## Архітектура системи

У роботі реалізовано такий процес обробки даних:

1. Емулятор генерує вимірювання трьох сенсорів: температури, вологості та освітленості.
2. Дані надсилаються POST-запитами до API Gateway.
3. Lambda Authorizer перевіряє ключ доступу.
4. Lambda Receiver перевіряє отримані дані та передає повідомлення до Amazon SQS.
5. Lambda Processor отримує повідомлення з черги, обробляє їх і зберігає результати в MySQL.
6. Початкові повідомлення додатково зберігаються в Amazon DynamoDB.
7. Через History API можна отримати історію вимірювань із MySQL або DynamoDB.

Для обробки помилкових повідомлень налаштовано Dead Letter Queue (DLQ).

## Використані технології

- **Amazon API Gateway** — приймання HTTP-запитів.
- **AWS Lambda** — виконання функцій Authorizer, Receiver, Processor та History.
- **Amazon SQS** — черга повідомлень.
- **Amazon SQS DLQ** — збереження повідомлень, які не вдалося обробити.
- **Amazon DynamoDB** — збереження початкових повідомлень від сенсорів.
- **Amazon RDS MySQL** — збереження оброблених вимірювань.
- **AWS Secrets Manager** — зберігання облікових даних для підключення до бази.
- **Terraform** — створення та налаштування інфраструктури AWS.
- **Python** — реалізація емулятора та Lambda-функцій.
- **Docker** — можливість запуску емулятора в контейнері.

## Структура проєкту

```text
lab3/
│
├── docs/
│   ├── ARCHITECTURE.md
│   ├── INGEST.md
│   ├── PROCESSING.md
│   ├── DATA.md
│   ├── DLQ.md
│   └── NOSQL.md
│
├── emulator/
│   ├── emulator.py
│   ├── local_receiver.py
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── README.md
│   └── .env.example
│
├── functions/
│   ├── authorizer/
│   ├── receiver/
│   ├── processor/
│   └── history/
│
└── terraform/
    ├── *.tf
    └── ...
```

## Розгортання в AWS

Для створення інфраструктури використовується Terraform. Перед розгортанням потрібно мати встановлені AWS CLI та Terraform, налаштований доступ до AWS і підготовлені ZIP-архіви Lambda-функцій.

### 1. Підготовка ZIP-архівів Lambda

Terraform використовує такі архіви:

| Функція | Архів |
|---|---|
| Authorizer | `functions/authorizer/authorizer.zip` |
| Receiver | `functions/receiver/receiver.zip` |
| Processor | `functions/processor/processor.zip` |
| History | `functions/history/history.zip` |

Для Authorizer та Receiver достатньо коду функції. Для Processor та History потрібно додатково включити бібліотеку PyMySQL.

Приклад підготовки архіву Processor у PowerShell:

```powershell
cd .\functions\processor

New-Item -ItemType Directory -Force package_build

Copy-Item .\lambda_function.py .\package_build\

python -m pip install -r .\requirements.txt -t .\package_build\

Compress-Archive -Path .\package_build\* -DestinationPath .\processor.zip -Force
```

Для History виконується аналогічна операція в папці `functions/history`, але з використанням її власного `requirements.txt` та створенням `history.zip`.

Для Authorizer та Receiver архіви створюються з відповідних файлів `lambda_function.py` без додаткових Python-залежностей.

Після пакування потрібно повернутися до кореневої папки `lab3` і перевірити наявність чотирьох ZIP-файлів.

### 2. Налаштування API-ключа

У Terraform використовується змінна `api_key`, яка позначена як `sensitive`.

Перейти до папки Terraform:

```powershell
cd .\terraform
```

Ініціалізувати Terraform:

```powershell
terraform init
```

Перевірити конфігурацію:

```powershell
terraform validate
```

Створити план розгортання:

```powershell
terraform plan -var="api_key=YOUR_API_KEY"
```

Замість `YOUR_API_KEY` потрібно вказати власний ключ доступу. Реальний ключ не потрібно записувати в README, GitHub або інші публічні файли.

### 3. Створення інфраструктури

Після перевірки плану можна створити ресурси AWS:

```powershell
terraform apply -var="api_key=YOUR_API_KEY"
```

Terraform створює необхідні ресурси та налаштовує взаємодію між ними.

У цій роботі використовується наявна база даних RDS з попередньої лабораторної роботи, щоб не створювати додаткову платну базу даних.

### 4. Перевірка API

Після розгортання використовується endpoint:

```text
https://rhghntp5g3.execute-api.eu-north-1.amazonaws.com/sensors
```

Надсилання тестового вимірювання виконується POST-запитом із заголовками `Content-Type` та `x-api-key`.

Приклад запиту наведено в `docs/INGEST.md`.

У разі успішного приймання API повертає статус `202 Accepted`.

## Запуск емулятора

Для запуску емулятора необхідно перейти до папки `emulator` та створити файл конфігурації:

```powershell
cd ..\emulator
Copy-Item .env.example .env
```

У файлі `.env` потрібно вказати адресу API, ключ доступу та інтервал між вимірюваннями.

Після встановлення залежностей емулятор запускається командами:

```powershell
pip install -r requirements.txt
python emulator.py
```

Для зупинки використовується `Ctrl+C`.

Також передбачено запуск емулятора через Docker. Детальні інструкції наведені у `emulator/README.md`.

## Отримання історії вимірювань

Для отримання історії використовується маршрут:

```http
GET /sensors/{sensor_id}/history
```

Підтримуються параметри:

- `source` — джерело даних (`mysql` або `dynamodb`).
- `from` — початок часового проміжку.
- `to` — кінець часового проміжку.
- `limit` — максимальна кількість результатів.

## Реалізовані додаткові завдання

- **DLQ:** налаштовано окрему чергу для повідомлень, які не вдалося обробити після повторних спроб.
- **DynamoDB:** додано збереження початкових повідомлень із використанням `sensor_id` як Partition Key та `measured_at` як Sort Key. History API підтримує отримання даних із цієї таблиці.

## Документація

Детальніше про окремі частини системи можна прочитати в папці `docs`:

- `ARCHITECTURE.md` — загальна архітектура системи.
- `INGEST.md` — приймання даних через API Gateway та SQS.
- `PROCESSING.md` — обробка повідомлень функцією Processor.
- `DATA.md` — збереження даних у MySQL та отримання історії.
- `DLQ.md` — налаштування та перевірка Dead Letter Queue.
- `NOSQL.md` — збереження сирих даних у DynamoDB.

## Висновок

У результаті роботи я побудував систему для приймання та обробки даних від IoT-сенсорів із використанням serverless-сервісів AWS. Реалізував передачу повідомлень через SQS, обробку за допомогою Lambda, збереження результатів у MySQL та початкових повідомлень у DynamoDB. Також налаштував DLQ для обробки помилкових повідомлень і перевірив роботу основних компонентів системи.