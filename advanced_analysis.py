
import re
import math
import pandas as pd
import numpy as np


def normalize(value):
    return re.sub(
        r"[\s_\-()/%]+",
        "",
        str(value).lower()
    )


def find_column(df, aliases):

    columns = {
        normalize(c): c
        for c in df.columns
    }

    for alias in aliases:

        key = normalize(alias)

        if key in columns:
            return columns[key]

    return None


def number(value):

    if value is None:
        return None

    value = float(value)

    return round(value, 6) if math.isfinite(value) else None


def ratio(a, b):

    return number(a / b * 100) if b else None


def numeric(df, column):

    return pd.to_numeric(
        df[column],
        errors="coerce"
    ).replace([np.inf, -np.inf], np.nan)


def records(df):

    return df.to_dict(
        orient="records"
    )


def analyze_sales(df):

    sales = find_column(df, [
        "매출", "매출액", "매출액(만원)",
        "매출(만원)", "sales", "revenue"
    ])

    cost = find_column(df, [
        "비용", "비용(만원)", "원가",
        "cost", "expenses"
    ])

    target = find_column(df, [
        "목표매출", "목표매출액",
        "목표매출(만원)", "목표매출액(만원)",
        "target", "target_sales"
    ])

    department = find_column(df, [
        "부서", "팀", "department", "team"
    ])

    month = find_column(df, [
        "월", "월별", "month"
    ])

    if not sales or not cost:
        return None

    data = pd.DataFrame({
        "sales": numeric(df, sales),
        "cost": numeric(df, cost)
    })

    if target:
        data["target"] = numeric(df, target)

    if department:
        data["department"] = df[department]

    if month:
        data["month"] = df[month]

    required = ["sales", "cost"]

    if target:
        required.append("target")

    valid = data.dropna(subset=required)

    if valid.empty:
        return None

    valid = valid.copy()

    valid["profit"] = (
        valid["sales"] - valid["cost"]
    )

    total_sales = valid["sales"].sum()
    total_cost = valid["cost"].sum()
    total_profit = valid["profit"].sum()

    result = {
        "analysis_type": "SALES",
        "valid_rows": len(valid),
        "excluded_rows": len(data) - len(valid),
        "total_sales": number(total_sales),
        "total_cost": number(total_cost),
        "total_profit": number(total_profit),
        "profit_margin_pct": ratio(
            total_profit, total_sales
        )
    }

    metrics = ["sales", "cost", "profit"]

    if target:

        metrics.append("target")

        total_target = valid["target"].sum()

        result["total_target"] = number(total_target)

        result["target_difference"] = number(
            total_sales - total_target
        )

        result["target_achievement_pct"] = ratio(
            total_sales,
            total_target
        )

    for key in ["department", "month"]:

        if key not in valid.columns:
            continue

        grouped = valid.groupby(
            key,
            dropna=False
        )[metrics].sum().reset_index()

        grouped["profit_margin_pct"] = (
            grouped["profit"]
            / grouped["sales"].replace(0, np.nan)
            * 100
        )

        if target:

            grouped["achievement_pct"] = (
                grouped["sales"]
                / grouped["target"].replace(0, np.nan)
                * 100
            )

        if key == "month":

            order = grouped[key].astype(str).str.extract(
                r"^(\d{1,2})(?:월)?$"
            )[0]

            if order.notna().all():

                grouped = grouped.assign(
                    _order=order.astype(int)
                ).sort_values("_order").drop(
                    columns="_order"
                )

                grouped["growth_pct"] = (
                    grouped["sales"].pct_change(
                        fill_method=None
                    ) * 100
                )

        result["by_" + key] = json_safe_records(
            grouped
        )

    return result


def json_safe_records(df):

    import json

    return json.loads(
        df.to_json(
            orient="records",
            force_ascii=False,
            date_format="iso"
        )
    )


def analyze_safety(df):

    workers = find_column(df, [
        "근로자수", "근로자", "workers",
        "worker_count", "employees"
    ])

    accidents = find_column(df, [
        "사고건수", "사고", "실제사고건수",
        "accidents", "accident_count"
    ])

    near = find_column(df, [
        "아차사고", "아차사고건수",
        "near_miss", "near_misses"
    ])

    trained = find_column(df, [
        "교육이수자수", "안전교육이수자수",
        "안전교육이수자", "교육이수자",
        "trained", "trained_workers"
    ])

    inspections = find_column(df, [
        "안전점검", "안전점검횟수",
        "점검횟수", "inspections"
    ])

    site = find_column(df, [
        "현장", "현장명", "site"
    ])

    month = find_column(df, [
        "월", "month"
    ])

    if not workers or not accidents:
        return None

    mapping = {
        "workers": workers,
        "accidents": accidents,
        "near_misses": near,
        "trained": trained,
        "inspections": inspections
    }

    data = pd.DataFrame({
        key: numeric(df, column)
        for key, column in mapping.items()
        if column is not None
    })

    result = {
        "analysis_type": "SAFETY",
        "rows": len(data),
        "totals": {},
        "notes": [
            "근로자 합계는 반복 관측 인원 합계임",
            "사고 건수 비율은 고유 근로자 재해율이 아님",
            "상관관계는 인과관계를 의미하지 않음"
        ]
    }

    for column in data.columns:

        result["totals"][column] = number(
            data[column].sum(min_count=1)
        )

    valid = data[
        ["workers", "accidents"]
    ].dropna()

    result["accidents_per_100_observations"] = ratio(
        valid["accidents"].sum(),
        valid["workers"].sum()
    )

    if "trained" in data.columns:

        valid = data[
            ["workers", "trained"]
        ].dropna()

        result["training_completion_pct"] = ratio(
            valid["trained"].sum(),
            valid["workers"].sum()
        )

    if "inspections" in data.columns:

        result["inspection_accident_correlation"] = number(
            data["inspections"].corr(
                data["accidents"]
            )
        )

    metrics = list(data.columns)

    if site:
        data["site"] = df[site]

    if month:
        data["month"] = df[month]

    for key in ["site", "month"]:

        if key in data.columns:

            grouped = data.groupby(
                key,
                dropna=False
            )[metrics].sum(
                min_count=1
            ).reset_index()

            result["by_" + key] = json_safe_records(
                grouped
            )

    return result


def analyze_trading(df, initial_balance=None):

    pnl = find_column(df, [
        "순손익", "순손익(usdt)",
        "실현손익", "net_pnl", "net_profit"
    ])

    balance = find_column(df, [
        "잔액", "잔액(usdt)",
        "청산후잔액", "청산후잔액(usdt)",
        "balance", "equity"
    ])

    fee = find_column(df, [
        "수수료", "거래수수료",
        "수수료(usdt)", "fee", "fees"
    ])

    direction = find_column(df, [
        "방향", "진입방향",
        "포지션", "direction", "side"
    ])

    date = find_column(df, [
        "청산일", "청산일시",
        "거래일", "date", "close_time"
    ])

    if not pnl:
        return None

    data = df.copy()

    if date:

        parsed = pd.to_datetime(
            data[date],
            errors="coerce"
        )

        if parsed.notna().all():

            data = data.assign(
                _date=parsed
            ).sort_values(
                "_date",
                kind="stable"
            )

    profits = numeric(data, pnl)

    if profits.isna().any():

        return {
            "analysis_type": "TRADING",
            "status": "INVALID_PNL_DATA",
            "invalid_rows": int(
                profits.isna().sum()
            )
        }

    if profits.empty:
        return None

    wins = profits[profits > 0]
    losses = profits[profits < 0]

    consecutive = 0
    max_consecutive = 0

    for value in profits:

        consecutive = (
            consecutive + 1 if value < 0 else 0
        )

        max_consecutive = max(
            consecutive,
            max_consecutive
        )

    result = {
        "analysis_type": "TRADING",
        "trades": len(profits),
        "wins": len(wins),
        "losses": len(losses),
        "breakeven": int((profits == 0).sum()),
        "win_rate_pct": ratio(
            len(wins), len(profits)
        ),
        "net_profit": number(profits.sum()),
        "average_win": number(wins.mean()),
        "average_loss": number(losses.mean()),
        "profit_factor": (
            number(wins.sum() / abs(losses.sum()))
            if len(losses) else None
        ),
        "max_consecutive_losses": max_consecutive
    }

    if fee:

        result["total_fees"] = number(
            numeric(data, fee).sum(min_count=1)
        )

    if initial_balance is None and balance:

        balances = numeric(data, balance)

        if balances.notna().all():

            inferred = float(
                balances.iloc[0] - profits.iloc[0]
            )

            expected = inferred + profits.cumsum()

            if inferred > 0 and np.allclose(
                balances,
                expected,
                atol=0.02,
                rtol=0
            ):

                initial_balance = inferred

                result["initial_balance_source"] = (
                    "INFERRED_FROM_RECONCILED_BALANCE"
                )

    elif initial_balance is not None:

        result["initial_balance_source"] = (
            "USER_PROVIDED"
        )

    if initial_balance is not None:

        initial_balance = float(initial_balance)

        if initial_balance <= 0:
            raise ValueError("초기 잔액은 양수 필요")

        equity = pd.Series(
            [initial_balance] + (
                initial_balance + profits.cumsum()
            ).tolist()
        )

        peaks = equity.cummax()

        drawdown = (
            (peaks - equity) / peaks * 100
        )

        result.update({
            "initial_balance": number(initial_balance),
            "final_balance": number(equity.iloc[-1]),
            "return_pct": ratio(
                profits.sum(),
                initial_balance
            ),
            "mdd_pct": number(drawdown.max()),
            "mdd_basis": "CLOSED_TRADE_EQUITY"
        })

    if direction:

        grouped = pd.DataFrame({
            "direction": data[direction],
            "pnl": profits
        }).groupby(
            "direction",
            dropna=False
        )["pnl"].agg(
            ["count", "sum", "mean"]
        ).reset_index()

        result["by_direction"] = json_safe_records(
            grouped
        )

    return result


def advanced_analyze(df, initial_balance=None):

    if not isinstance(df, pd.DataFrame):
        raise TypeError("DataFrame 필요")

    if len(df) > 50000 or len(df.columns) > 200:
        raise ValueError("데이터 허용 범위 초과")

    result = {
        "rows": len(df),
        "columns": len(df.columns),
        "missing_values": int(
            df.isna().sum().sum()
        ),
        "duplicate_rows": int(
            df.duplicated().sum()
        ),
        "specialized_analysis": []
    }

    for analyzer in [
        analyze_sales,
        analyze_safety
    ]:

        analysis = analyzer(df)

        if analysis is not None:

            result["specialized_analysis"].append(
                analysis
            )

    trading = analyze_trading(
        df,
        initial_balance
    )

    if trading is not None:

        result["specialized_analysis"].append(
            trading
        )

    numeric_data = df.select_dtypes(
        include="number"
    ).replace(
        [np.inf, -np.inf],
        np.nan
    )

    numeric_data = numeric_data.iloc[:, :20]

    result["numeric_statistics"] = (
        json_safe_records(
            numeric_data.describe().T.reset_index()
        )
        if len(numeric_data.columns)
        and len(numeric_data)
        else []
    )

    result["correlation"] = (
        json_safe_records(
            numeric_data.corr().reset_index()
        )
        if len(numeric_data.columns) >= 2
        else []
    )

    return result
