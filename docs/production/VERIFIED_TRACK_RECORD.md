# Independent verification of the QuantForg track record

Only the account owner can do this: it needs your own sign-up and the MT5
**investor (read-only) password**, which QuantForg never asks for or stores.
The investor password cannot place or change trades.

## Option A: Myfxbook (most recognised)
1. Create an account at myfxbook.com and confirm your email.
2. Portfolio > Add account > MetaTrader 5.
3. Enter the broker server, the MT5 account number and the **investor
   password** (in MT5: Tools > Options > Server > Change > Investor).
4. Wait for the first update (usually a few minutes).
5. Account settings > Privacy: set the account to public, and in
   "Track record" request verification of **track record** and **trading
   privileges** (Myfxbook checks with the broker).
6. Copy the public account link (https://www.myfxbook.com/members/...).

## Option B: FXBlue
1. Sign up at fxblue.com.
2. Install the FXBlue Publisher on MT5 or use the "Investor password"
   connection option, with the same read-only investor password.
3. Make the account public and copy its link
   (https://www.fxblue.com/users/...).

## Show it on QuantForg
Admin > Control > Robot settings > "Independent verification link": paste
the https link and save. The Track record page then shows "Independently
verified" with the link. Only https links on myfxbook.com, fxblue.com,
mql5.com or fxbook.com are accepted.

## Notes
- Verification starts from the day you connect it; older trades are only
  shown if they are in the account history.
- Use the same MT5 account the robot trades, otherwise the public record and
  the QuantForg journal will not match.
