def generate_signals(df):
    close = df["close"] if "close" in df.columns else df.select_dtypes("number").iloc[:, 0]
    fast = close.rolling(window=5, min_periods=1).mean()
    slow = close.rolling(window=20, min_periods=1).mean()
    return (fast > slow).astype(int)
