"""Restaure le catalogue des critères de service et les critères des formules standard.

Ne supprime ni ne modifie rien : crée seulement ce qui manque, et peut être relancée sans risque.
- Critères : chaque critère d'origine absent (repéré par son code) est recréé ; un critère
  existant n'est jamais modifié.
- Formules : une formule standard (STARTER, BRONZE, SILVER, GOLD, PLATINUM) qui n'a plus aucun
  critère retrouve ceux d'origine ; une formule qui en a déjà garde les siens.
Contrats, tickets, rapports, organisations, utilisateurs et SLA ne sont pas touchés.

    python manage.py restaurer_criteres
"""
import importlib

from django.core.management.base import BaseCommand
from django.db import transaction

from contracts.models import ContractType, ServiceFeature

# Liste d'origine : la même que celle de l'installation (migration 0007).
SEED = importlib.import_module("contracts.migrations.0007_seed_formulas_and_features")


class Command(BaseCommand):
    help = "Recrée les critères de service manquants et complète les formules standard vides."

    @transaction.atomic
    def handle(self, *args, **options):
        created = 0
        for code, name, category, order, description in SEED.CRITERIA:
            _feature, was_created = ServiceFeature.objects.get_or_create(code=code, defaults={
                "name": name, "category": category, "order": order, "description": description, "is_active": True,
            })
            created += was_created

        completed = []
        for item in SEED.FORMULAS:
            formula = ContractType.objects.filter(name=item["name"]).first()
            if formula is None or formula.features.exists():
                continue
            formula.features.set(ServiceFeature.objects.filter(code__in=item["features"]))
            completed.append(formula.name)

        self.stdout.write(f"{created} critère(s) recréé(s) sur {len(SEED.CRITERIA)}.")
        self.stdout.write(f"{len(completed)} formule(s) complétée(s)" + (f" : {', '.join(completed)}." if completed else "."))
        empty = list(ContractType.objects.filter(features__isnull=True).values_list("name", flat=True))
        if empty:
            self.stdout.write(self.style.WARNING(
                "Sans aucun critère (à cocher dans Administration → Formules) : " + ", ".join(empty) + "."))
        self.stdout.write(self.style.SUCCESS("Terminé. Rien n'a été supprimé."))
