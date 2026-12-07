"""O "dia" da loja é o dia em Manaus (TZ_LOJA), não o dia em UTC."""

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.config import settings


def fuso_loja() -> ZoneInfo:
    return ZoneInfo(settings.tz_loja)


def dia_local(agora: datetime) -> date:
    return agora.astimezone(fuso_loja()).date()


def inicio_do_dia(dia: date) -> datetime:
    """Meia-noite do dia na loja, como datetime com fuso (o PostgreSQL compara em UTC)."""
    return datetime.combine(dia, time.min, fuso_loja())


def fim_do_dia(dia: date) -> datetime:
    """Meia-noite do dia seguinte (intervalo aberto: criado_em < fim)."""
    return inicio_do_dia(dia + timedelta(days=1))
