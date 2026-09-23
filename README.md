# Bot de copy trading Pump.fun (Telegram)

Copie automatiquement les achats/ventes de wallets Solana ciblés sur Pump.fun,
avec pilotage via Telegram.

## Architecture
- **PumpPortal** (gratuit) : websocket temps réel pour détecter les trades des
  wallets suivis, + API pour construire les transactions de swap.
- **Ta clé privée ne quitte jamais ta machine** : PumpPortal te renvoie une
  transaction non signée, tu la signes toi-même localement (`trader.py`).
- **Helius RPC** (gratuit, 100k requêtes/jour) : pour broadcaster tes
  transactions signées sur Solana.
- **python-telegram-bot** : contrôle à distance.

## Installation

```bash
pip install -r requirements.txt
cp .env.example .env
```

Remplis `.env` :
1. `TRADER_PRIVATE_KEY` — clé privée (base58) du wallet qui va trader. **Utilise
   un wallet dédié avec seulement les fonds que tu es prêt à risquer, jamais
   ton wallet principal.**
2. `SOLANA_RPC_URL` — crée un compte gratuit sur https://www.helius.dev,
   récupère ton URL RPC.
3. `TELEGRAM_BOT_TOKEN` — parle à [@BotFather](https://t.me/BotFather) sur
   Telegram, `/newbot`, copie le token.
4. `TELEGRAM_ALLOWED_CHAT_ID` — envoie `/start` à
   [@userinfobot](https://t.me/userinfobot) pour récupérer ton chat_id.
   Ça empêche n'importe qui d'autre de piloter ton bot.
5. `DRY_RUN=true` — **laisse sur `true` pour commencer.** Le bot détecte les
   trades et t'envoie les notifications, sans jamais envoyer de vraie
   transaction. Bascule sur `false` seulement quand tu as vérifié que tout se
   comporte comme prévu.

## Lancer le bot

```bash
python3 main.py
```

Puis sur Telegram, envoie `/start` au bot pour voir les commandes.

## Commandes Telegram
- `/addwallet <adresse>` — suit un nouveau wallet
- `/removewallet <adresse>` — arrête de le suivre
- `/wallets` — liste les wallets suivis
- `/pause` / `/resume` — coupe/relance la copie (démarre en pause par défaut)
- `/setsize fixed 0.05` — 0.05 SOL fixe par trade copié
- `/setsize percentage 10` — copie 10% de la taille du trade original
- `/setlosslimit 1` — coupe automatiquement le bot après 1 SOL dépensé sur la
  journée (`/setlosslimit off` pour désactiver)
- `/status` — état actuel
- `/balance` — solde SOL du wallet du bot

## Limites connues de ce premier jet
- La limite de perte quotidienne compte le **SOL dépensé en achats**, pas le
  P&L réel (il faudrait suivre la valeur des positions ouvertes pour un vrai
  stop-loss — dis-moi si tu veux qu'on l'ajoute).
- Pas de gestion fine du slippage par trade (valeur globale dans `config.py`).
- Le RPC public gratuit d'Helius peut rate-limiter en cas de forte activité
  simultanée sur plusieurs wallets suivis.
- Aucune persistance des positions ouvertes (pour calculer un P&L, il faudra
  ajouter un suivi des soldes de tokens détenus).

## Sécurité
- Ne mets dans le wallet du bot que ce que tu es prêt à perdre.
- `.env` contient ta clé privée : ne le commite jamais dans un repo public,
  ajoute-le à `.gitignore`.
- Le copy trading de memecoins comporte un risque réel de slippage et de
  décalage (le wallet copié agit souvent plus vite que ton bot ne peut
  réagir) : ce n'est pas une garantie de rentabilité.
