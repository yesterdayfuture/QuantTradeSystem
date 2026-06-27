import pandas as pd


def generate_signals(df):
    if "rsi_14" not in df.columns:
        return pd.Series(0, index=df.index)

    rsi = pd.to_numeric(df["rsi_14"], errors="coerce").fillna(50)
    signals = pd.Series(0, index=df.index)
    signals[rsi < 30] = 1
    signals[rsi > 70] = 0
    return signals.ffill().fillna(0)