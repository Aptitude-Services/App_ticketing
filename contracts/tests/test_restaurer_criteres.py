"""Commande restaurer_criteres : catalogue des critères supprimé dans l'administration."""
from io import StringIO

import pytest
from django.core.management import call_command

from contracts.models import ContractType, ServiceFeature
from sla.models import SLA

pytestmark = pytest.mark.django_db


def _run():
    out = StringIO()
    call_command("restaurer_criteres", stdout=out)
    return out.getvalue()


def test_restores_wiped_catalogue_and_standard_formulas():
    ServiceFeature.objects.all().delete()  # situation du serveur : « 0 / 0 » sur chaque formule
    custom = ContractType.objects.create(name="FREE", sla=SLA.objects.first())
    out = _run()
    assert ServiceFeature.objects.count() == 23
    assert ContractType.objects.get(name="GOLD").features.count() == 12
    assert ContractType.objects.get(name="BRONZE").features.count() == 3
    assert not custom.features.exists() and "FREE" in out  # formule maison : signalée, pas inventée


def test_keeps_existing_choices_and_can_run_twice():
    bronze = ContractType.objects.get(name="BRONZE")
    kept = ServiceFeature.objects.get(code="gestion_spares")
    kept.name = "Spares (renommé)"
    kept.save()
    bronze.features.set([kept])
    _run()
    kept.refresh_from_db()
    assert kept.name == "Spares (renommé)"
    assert list(bronze.features.all()) == [kept]
    assert "0 critère(s) recréé(s)" in _run()
