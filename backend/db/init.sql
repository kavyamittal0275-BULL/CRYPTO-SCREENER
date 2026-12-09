-- Enable TimescaleDB extension
CREATE EXTENSION IF NOT EXISTS timescaledb;

-- 1. Raw multi-timeframe OHLCV market data
CREATE TABLE IF NOT EXISTS ohlcv_candles (
    time            TIMESTAMPTZ      NOT NULL,
    exchange        VARCHAR(32)      NOT NULL,
    symbol          VARCHAR(40)      NOT NULL,
    market_type     VARCHAR(16)      NOT NULL DEFAULT 'spot', -- 'spot' | 'swap'
    timeframe       VARCHAR(8)       NOT NULL,                -- '4h' | '1d' | '3d'
    open            DOUBLE PRECISION NOT NULL,
    high            DOUBLE PRECISION NOT NULL,
    low             DOUBLE PRECISION NOT NULL,
    close           DOUBLE PRECISION NOT NULL,
    volume          DOUBLE PRECISION NOT NULL,
    quote_volume    DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    PRIMARY KEY (time, exchange, symbol, market_type, timeframe)
);

SELECT create_hypertable('ohlcv_candles', 'time', if_not_exists => TRUE, chunk_time_interval => INTERVAL '30 days');
CREATE INDEX IF NOT EXISTS idx_ohlcv_lookup ON ohlcv_candles (symbol, timeframe, exchange, time DESC);

-- Enable Timescale compression for historical candles older than 14 days
ALTER TABLE ohlcv_candles SET (
    timescaledb.compress,
    timescaledb.compress_segmentby = 'exchange, symbol, market_type, timeframe'
);
SELECT add_compression_policy('ohlcv_candles', INTERVAL '14 days', if_not_exists => TRUE);

-- 2. Perpetual Derivatives Metrics (Open Interest & Funding Rates)
CREATE TABLE IF NOT EXISTS derivatives_metrics (
    time                TIMESTAMPTZ      NOT NULL,
    exchange            VARCHAR(32)      NOT NULL,
    symbol              VARCHAR(40)      NOT NULL,
    open_interest_usd   DOUBLE PRECISION NOT NULL,
    oi_change_24h_pct   DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    oi_change_7d_pct    DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    funding_rate        DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    funding_annualized  DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    mark_price          DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    PRIMARY KEY (time, exchange, symbol)
);

SELECT create_hypertable('derivatives_metrics', 'time', if_not_exists => TRUE, chunk_time_interval => INTERVAL '14 days');
CREATE INDEX IF NOT EXISTS idx_deriv_lookup ON derivatives_metrics (symbol, exchange, time DESC);

-- 3. Engineered Feature Cache (4H / 1D / 3D snapshots)
CREATE TABLE IF NOT EXISTS feature_snapshots (
    time                TIMESTAMPTZ      NOT NULL,
    symbol              VARCHAR(40)      NOT NULL,
    exchange            VARCHAR(32)      NOT NULL,
    timeframe           VARCHAR(8)       NOT NULL,
    bbw_percentile_90d  DOUBLE PRECISION,
    kc_squeeze_on       BOOLEAN,
    rvol_20d            DOUBLE PRECISION,
    obv_bullish_div     BOOLEAN,
    cmf_20              DOUBLE PRECISION,
    ema_stack_aligned   BOOLEAN,
    macd_hist           DOUBLE PRECISION,
    adx_14              DOUBLE PRECISION,
    plus_di             DOUBLE PRECISION,
    minus_di            DOUBLE PRECISION,
    rsi_14              DOUBLE PRECISION,
    alpha_btc_7d        DOUBLE PRECISION,
    alpha_btc_14d       DOUBLE PRECISION,
    alpha_eth_7d        DOUBLE PRECISION,
    atr_14              DOUBLE PRECISION,
    feature_payload     JSONB            NOT NULL DEFAULT '{}'::jsonb,
    PRIMARY KEY (time, symbol, exchange, timeframe)
);

SELECT create_hypertable('feature_snapshots', 'time', if_not_exists => TRUE, chunk_time_interval => INTERVAL '30 days');

-- 4. Screener & ML Forecast Results
CREATE TABLE IF NOT EXISTS breakout_candidates (
    scan_id                 UUID             NOT NULL,
    scanned_at              TIMESTAMPTZ      NOT NULL,
    symbol                  VARCHAR(40)      NOT NULL,
    exchange                VARCHAR(32)      NOT NULL,
    market_type             VARCHAR(16)      NOT NULL,
    price                   DOUBLE PRECISION NOT NULL,
    volume_24h_usd          DOUBLE PRECISION NOT NULL,
    confluence_score        DOUBLE PRECISION NOT NULL,
    ml_score                DOUBLE PRECISION NOT NULL,
    technical_score         DOUBLE PRECISION NOT NULL,
    derivatives_score       DOUBLE PRECISION NOT NULL,
    prob_7d_breakout        DOUBLE PRECISION NOT NULL,
    prob_15d_breakout       DOUBLE PRECISION NOT NULL,
    entry_zone_low          DOUBLE PRECISION NOT NULL,
    entry_zone_high         DOUBLE PRECISION NOT NULL,
    stop_loss               DOUBLE PRECISION NOT NULL,
    take_profit_7d          DOUBLE PRECISION NOT NULL,
    take_profit_15d         DOUBLE PRECISION NOT NULL,
    risk_reward_7d          DOUBLE PRECISION NOT NULL,
    risk_reward_15d         DOUBLE PRECISION NOT NULL,
    forecast_cones          JSONB            NOT NULL,
    catalysts               JSONB            NOT NULL DEFAULT '[]'::jsonb,
    metrics_snapshot        JSONB            NOT NULL DEFAULT '{}'::jsonb,
    gemini_thesis           JSONB,
    PRIMARY KEY (scanned_at, scan_id, symbol, exchange)
);

SELECT create_hypertable('breakout_candidates', 'scanned_at', if_not_exists => TRUE, chunk_time_interval => INTERVAL '30 days');
CREATE INDEX IF NOT EXISTS idx_candidates_score ON breakout_candidates (scanned_at DESC, confluence_score DESC);
