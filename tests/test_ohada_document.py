"""
Test d'extraction des indicateurs financiers sur un document OHADA réel.

Ce fichier simule le texte OCR issu du bilan financier visible dans les captures
d'écran. Il couvre les 4 sections du rapport OHADA :
  - ACTIF (Bilan)
  - PASSIF (Bilan)
  - COMPTE DE RÉSULTAT
  - FLUX (Tableau des flux de trésorerie)

Les valeurs de référence proviennent du document scanné (années 2020-2023).
Note : le moteur de parsing assigne les années dynamiquement (4 dernières années),
donc les clés d'année dans les assertions sont calculées à l'exécution.
"""
import datetime
import unittest

from app.services.parsing_service import ParsingService

# ---------------------------------------------------------------------------
# Texte OCR simulé – reproduction fidèle du document OHADA scanné
# ---------------------------------------------------------------------------
SAMPLE_OCR_TEXT = """\
ACTIF

AD IMMOBILISATIONS INCORPORELLES (Net) 3 0 0 0 0
AE Frais de développement et de prospection
AF Brevets licences logiciels et droits similaires
AG Fonds commercial et droit au bail
AH Autres immobilisations incorporelles
AI IMMOBILISATIONS CORPORELLES (Net) 3 0 3086745557 3013398763 3613085970
AJ Terrains 181902923 181902923 181902923
AK Batiments 224108725 221015182 225300466
AL Amenagements agencements et installations 679500 679500
AM Materiel mobilier et actifs biologiques 726021427 1255388837 836867991
AN Materiel de transport 1954712482 1354212321 2368275090
AP Avances et Acomptes verses sur Immobilisations 3
AQ IMMOBILISATIONS FINANCIERES 4 0 2458324515 2391100327 2391905327
AR Titres de participation 2308502253 2044502253 2044502253
AS Autres immobilisations financieres 149822262 346598074 347403074
AZ TOTAL ACTIF IMMOBILISE 0 5545070072 5404499090 6004991297

BA ACTIF CIRCULANT HAO 5
BB STOCKS ET ENCOURS 5 0 3000000 3000000 8000000
BH Marchandises et Produits finis 6 3000000 3000000 8000000
BG CREANCES ET EMPLOIS ASSIMILES 0 3605817328 5745513535 7525697774
BH Fournisseurs avances versees 17 28481584 106995076 30587069
BI Clients 7 2754782307 4221751317 5561359344
BJ Apporteurs associes et groupe ou Comptes de liaison 8 822553437 1416767142 1933751361
BK TOTAL ACTIF CIRCULANT 0 3608817328 5748513535 7533697774

BQ Titres de placement 9
BR Valeurs a encaisser 10
BS Banques cheques postaux caisse et assimiles 11 916132736 626565797 315810163
BT TRESORERIE-ACTIF 0 916132736 626565797 315810163

BU Ecart de conversion-Actif 12
BZ TOTAL GENERAL 0 10070020136 11779578422 13854499234

PASSIF

CA Capital 13 2000000 500000000 500000000 500000000
CB Apporteurs capital non appele 13
CD Primes liees au capital social 14
CE Ecarts de reevaluation
CF Reserves indisponibles 14 50430478 50430478 100000000
CG Reserves libres 14 3862291615 3735210555 3748512035
CH Report a nouveau
CI Resultat net de lexercice 370919940 62871002 1744472878
CL Subventions dinvestissement 15
CM Provisions reglementees 15
CP TOTAL CAPITAUX PROPRES ET RESSOURCES ASSIMILEES 0 4285641033 4348512035 6092984913

DA Emprunts obligatoires
DB Emprunts et dettes aupres des etablissements de credit 1691793288 1168158703 604592885
DC Avances recues de lEtat
DD TOTAL DETTES FINANCIERES ET RESSOURCES ASSIMILEES 0 1823007246 1318447291 738630299
DF TOTAL RESSOURCES STABLES 0 6108648279 5666959326 6831615212

DG Dettes circulantes HAO 5 6750000 24160247 30472182
DH Clients avances recues 52305000 24160247 30472182
DI Fournisseurs dexploitation 17 2954313035 4791382820 4423379090
DK Dettes fiscales et sociales 18 646914038 684362349 1861668962
DM Autres dettes 300960236 319414805 318226852
DN Comptes courants Associes Groupes 19
DP TOTAL PASSIF CIRCULANT 0 3961242309 5819320221 6633747086

DQ Banques credits descompte 20
DR Banques etablissements financiers et credits de tresorerie 20 129548 293298875 389136936
DT TRESORERIE-PASSIF 0 129548 293298875 389136936

DV Ecart de conversion-Passif 12
DZ TOTAL GENERAL 0 10070020136 11779578422 13854499234

COMPTE DE RESULTAT

TA Ventes de marchandises 21 1875770606 2426848332 3108362740
RA Achats de marchandises 22 -1095385887 -968291346 -889033706
RB Variation de stocks de marchandises 6
XA MARGE COMMERCIALE 0 780384719 1458556986 2219329034

TB Ventes de produits fabriques 21 1508513868
TC Travaux services vendus 21 7239331316 10497260675 9813259415
TD Activites diverses 21 15972900 13069500
XB CHIFFRE DAFFAIRES 0 10637065090 12940081907 12934891655

TE Production stockee
TF Production immobilisee
TG Subventions dexploitation 22733920 27575680 23262800
TH Autres produits
TI Transferts de charges dexploitation 12 548872759 509919819 711059764
RC Achats de matieres premieres et fournitures liees 22 -4566772427 -6733898038 -6084908233
RD Variation de stocks de matieres premieres
RE Autres achats
RF Variation de stocks dautres approvisionnements
RG Transports 23 -24036339 -208003148 -74300105
RH Services exterieurs 24 -1338050170 -2195279243 -1538017020
RI Impots et taxes 25 -56765893 -230993525 -201061491
RJ Autres charges 26 -30903775 -20623397 -7966841
XC VALEUR AJOUTEE 0 4053757278 3116487709 4672726823

RK Charges de personnel 27 -1142887671 -1236904225 -1043381164
XD EXCEDENT BRUT DEXPLOITATION 0 2910869607 1879583483 3829345659

TJ Reprises damortissements provisions et depreciations 28
RL Dotations aux amortissements aux provisions et depreciations -2125277670 -1580605917 -1305650257
XE RESULTAT DEXPLOITATION 0 785591937 298977568 2523885402

TK Revenus financiers et assimiles 29 8459304 27052417 -407714
TL Reprises de provisions et depreciations financieres 28
TM Transferts de charges financieres 12
RM Frais financiers et charges assimilees 29 -192723762 -181268117 -138422408
RN Dotations aux provisions et aux depreciations financieres
XF RESULTAT FINANCIER 0 -184264458 -154215700 -138014694

XG RESULTAT DES ACTIVITES ORDINAIRES 0 601327479 144761868 2385680708

TN Produits des cessions dimmobilisations 30 18050000 47580000 6150000
TO Autres Produits HAO 30 45001253 80655571 13249776
RO Valeurs comptables des cessions dimmobilisations 30 -41265682 -21000000
RP Autres Charges HAO 30 -46074760 -59726516 -4246246
XH RESULTAT HORS ACTIVITES ORDINAIRES 0 -24289189 47509955 15153630

RQ Participation des travailleurs 30
RS Impots sur le resultat 37 -206119350 -129400819 -656361360
XI RESULTAT NET 0 370919940 62871002 1744472878

FLUX

FI Encaissements lies aux cessions dimmobilisations incorporelles et corporelles 47580000 1150000
FJ Encaissements lies aux cessions dimmobilisations financieres 271294724 2590000
FK Augmentations de capital par apports nouveaux 488000000
FL Subventions dinvestissement recues
FM Prelevements sur le capital 488000000
FN Dividendes verses -370919940 -13301480
FO Emprunts
FP Autres dettes financieres diverses
FQ Remboursements des emprunts et autres dettes financieres -522464369 -962295426
"""


def _years():
    """Retourne les 4 dernières années dynamiquement (même logique que le parser)."""
    y = datetime.datetime.now().year
    return [str(y - 3), str(y - 2), str(y - 1), str(y)]


# ===========================================================================
# Helpers
# ===========================================================================

def _find_item(items, ref: str):
    """Retourne le FinancialLineItem correspondant à une référence, ou None."""
    for item in items:
        if item.ref == ref:
            return item
    return None


def _val(item, year_offset: int):
    """
    Retourne la valeur d'un item pour l'année [current-3+offset].
    year_offset 0 = plus ancienne, 3 = année courante.
    """
    return item.values.get(_years()[year_offset])


# ===========================================================================
# Tests
# ===========================================================================

class TestOhadaParsing(unittest.TestCase):
    """Vérifie que le parsing identifie correctement les 4 sections."""

    @classmethod
    def setUpClass(cls):
        cls.result = ParsingService.parse_financial_text(SAMPLE_OCR_TEXT)
        cls.actif = cls.result["actif"]
        cls.passif = cls.result["passif"]
        cls.cr = cls.result["compte_resultat"]
        cls.flux = cls.result["flux"]

    # ------------------------------------------------------------------
    # Structure générale
    # ------------------------------------------------------------------

    def test_all_sections_present(self):
        self.assertIsNotNone(self.actif,          "Section ACTIF manquante")
        self.assertIsNotNone(self.passif,         "Section PASSIF manquante")
        self.assertIsNotNone(self.cr,             "Section COMPTE DE RÉSULTAT manquante")
        self.assertIsNotNone(self.flux,           "Section FLUX manquante")

    def test_statement_types(self):
        self.assertEqual(self.actif.statement_type, "ACTIF")
        self.assertEqual(self.passif.statement_type, "PASSIF")
        self.assertEqual(self.cr.statement_type, "COMPTE DE RÉSULTAT")
        self.assertEqual(self.flux.statement_type, "FLUX")

    # ------------------------------------------------------------------
    # ACTIF – indicateurs clés
    # ------------------------------------------------------------------

    def test_actif_refs_present(self):
        refs = {item.ref for item in self.actif.items}
        for ref in ["AD", "AI", "AQ", "AZ", "BB", "BG", "BT", "BZ"]:
            self.assertIn(ref, refs, f"Ref ACTIF '{ref}' non trouvée")

    def test_actif_AI_immobilisations_corporelles(self):
        item = _find_item(self.actif.items, "AI")
        self.assertIsNotNone(item)
        # Valeur 2021 → year_offset 1 → 3 086 745 557
        self.assertAlmostEqual(_val(item, 1), 3_086_745_557.0, delta=1)
        # Valeur 2022 → year_offset 2 → 3 013 398 763
        self.assertAlmostEqual(_val(item, 2), 3_013_398_763.0, delta=1)
        # Valeur 2023 → year_offset 3 → 3 613 085 970
        self.assertAlmostEqual(_val(item, 3), 3_613_085_970.0, delta=1)

    def test_actif_AQ_immobilisations_financieres(self):
        item = _find_item(self.actif.items, "AQ")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 1), 2_458_324_515.0, delta=1)
        self.assertAlmostEqual(_val(item, 2), 2_391_100_327.0, delta=1)
        self.assertAlmostEqual(_val(item, 3), 2_391_905_327.0, delta=1)

    def test_actif_AZ_total_immobilise(self):
        item = _find_item(self.actif.items, "AZ")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 1), 5_545_070_072.0, delta=1)
        self.assertAlmostEqual(_val(item, 2), 5_404_499_090.0, delta=1)
        self.assertAlmostEqual(_val(item, 3), 6_004_991_297.0, delta=1)

    def test_actif_BB_stocks(self):
        item = _find_item(self.actif.items, "BB")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 1), 3_000_000.0, delta=1)
        self.assertAlmostEqual(_val(item, 3), 8_000_000.0, delta=1)

    def test_actif_BT_tresorerie(self):
        item = _find_item(self.actif.items, "BT")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 1), 916_132_736.0, delta=1)
        self.assertAlmostEqual(_val(item, 2), 626_565_797.0, delta=1)
        self.assertAlmostEqual(_val(item, 3), 315_810_163.0, delta=1)

    def test_actif_BZ_total_general(self):
        item = _find_item(self.actif.items, "BZ")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 1), 10_070_020_136.0, delta=1)
        self.assertAlmostEqual(_val(item, 2), 11_779_578_422.0, delta=1)
        self.assertAlmostEqual(_val(item, 3), 13_854_499_234.0, delta=1)

    # ------------------------------------------------------------------
    # PASSIF – indicateurs clés
    # ------------------------------------------------------------------

    def test_passif_refs_present(self):
        refs = {item.ref for item in self.passif.items}
        for ref in ["CA", "CP", "DD", "DF", "DP", "DT", "DZ"]:
            self.assertIn(ref, refs, f"Ref PASSIF '{ref}' non trouvée")

    def test_passif_CA_capital(self):
        item = _find_item(self.passif.items, "CA")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 0), 2_000_000.0,   delta=1)   # 2020
        self.assertAlmostEqual(_val(item, 1), 500_000_000.0, delta=1)   # 2021

    def test_passif_CP_capitaux_propres(self):
        item = _find_item(self.passif.items, "CP")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 1), 4_285_641_033.0, delta=1)
        self.assertAlmostEqual(_val(item, 2), 4_348_512_035.0, delta=1)
        self.assertAlmostEqual(_val(item, 3), 6_092_984_913.0, delta=1)

    def test_passif_DD_dettes_financieres(self):
        item = _find_item(self.passif.items, "DD")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 1), 1_823_007_246.0, delta=1)
        self.assertAlmostEqual(_val(item, 3), 738_630_299.0,   delta=1)

    def test_passif_DP_passif_circulant(self):
        item = _find_item(self.passif.items, "DP")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 1), 3_961_242_309.0, delta=1)
        self.assertAlmostEqual(_val(item, 3), 6_633_747_086.0, delta=1)

    def test_passif_DT_tresorerie(self):
        item = _find_item(self.passif.items, "DT")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 2), 293_298_875.0, delta=1)
        self.assertAlmostEqual(_val(item, 3), 389_136_936.0, delta=1)

    def test_passif_DZ_total_general(self):
        item = _find_item(self.passif.items, "DZ")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 1), 10_070_020_136.0, delta=1)
        self.assertAlmostEqual(_val(item, 3), 13_854_499_234.0, delta=1)

    # Vérification équilibre : Total Actif == Total Passif
    def test_bilan_equilibre(self):
        actif_bz  = _find_item(self.actif.items,  "BZ")
        passif_dz = _find_item(self.passif.items, "DZ")
        for offset in range(4):
            a = _val(actif_bz,  offset)
            p = _val(passif_dz, offset)
            if a is not None and p is not None:
                self.assertAlmostEqual(a, p, delta=1,
                    msg=f"Déséquilibre bilan à year_offset={offset}: ACTIF={a} ≠ PASSIF={p}")

    # ------------------------------------------------------------------
    # COMPTE DE RÉSULTAT – indicateurs SIG
    # ------------------------------------------------------------------

    def test_cr_refs_present(self):
        refs = {item.ref for item in self.cr.items}
        for ref in ["TA", "RA", "XA", "XB", "XC", "XD", "XE", "XF", "XG", "XH", "XI"]:
            self.assertIn(ref, refs, f"Ref CR '{ref}' non trouvée")

    def test_cr_TA_ventes_marchandises(self):
        item = _find_item(self.cr.items, "TA")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 0), 1_875_770_606.0, delta=1)
        self.assertAlmostEqual(_val(item, 1), 2_426_848_332.0, delta=1)
        self.assertAlmostEqual(_val(item, 2), 3_108_362_740.0, delta=1)

    def test_cr_XA_marge_commerciale(self):
        item = _find_item(self.cr.items, "XA")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 1), 780_384_719.0,   delta=1)
        self.assertAlmostEqual(_val(item, 2), 1_458_556_986.0, delta=1)
        self.assertAlmostEqual(_val(item, 3), 2_219_329_034.0, delta=1)

    def test_cr_XB_chiffre_affaires(self):
        item = _find_item(self.cr.items, "XB")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 1), 10_637_065_090.0, delta=1)
        self.assertAlmostEqual(_val(item, 2), 12_940_081_907.0, delta=1)
        self.assertAlmostEqual(_val(item, 3), 12_934_891_655.0, delta=1)

    def test_cr_XC_valeur_ajoutee(self):
        item = _find_item(self.cr.items, "XC")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 1), 4_053_757_278.0, delta=1)
        self.assertAlmostEqual(_val(item, 2), 3_116_487_709.0, delta=1)
        self.assertAlmostEqual(_val(item, 3), 4_672_726_823.0, delta=1)

    def test_cr_XD_excedent_brut(self):
        item = _find_item(self.cr.items, "XD")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 1), 2_910_869_607.0, delta=1)
        self.assertAlmostEqual(_val(item, 2), 1_879_583_483.0, delta=1)
        self.assertAlmostEqual(_val(item, 3), 3_829_345_659.0, delta=1)

    def test_cr_XE_resultat_exploitation(self):
        item = _find_item(self.cr.items, "XE")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 1), 785_591_937.0, delta=1)
        self.assertAlmostEqual(_val(item, 2), 298_977_568.0, delta=1)
        self.assertAlmostEqual(_val(item, 3), 2_523_885_402.0, delta=1)

    def test_cr_XF_resultat_financier(self):
        item = _find_item(self.cr.items, "XF")
        self.assertIsNotNone(item)
        # Valeurs négatives
        self.assertAlmostEqual(_val(item, 1), -184_264_458.0, delta=1)
        self.assertAlmostEqual(_val(item, 2), -154_215_700.0, delta=1)
        self.assertAlmostEqual(_val(item, 3), -138_014_694.0, delta=1)

    def test_cr_XG_resultat_activites_ordinaires(self):
        item = _find_item(self.cr.items, "XG")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 1), 601_327_479.0, delta=1)
        self.assertAlmostEqual(_val(item, 2), 144_761_868.0, delta=1)
        self.assertAlmostEqual(_val(item, 3), 2_385_680_708.0, delta=1)

    def test_cr_XH_resultat_hao(self):
        item = _find_item(self.cr.items, "XH")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 2), 47_509_955.0,   delta=1)
        self.assertAlmostEqual(_val(item, 3), 15_153_630.0,   delta=1)

    def test_cr_XI_resultat_net(self):
        item = _find_item(self.cr.items, "XI")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 1), 370_919_940.0,   delta=1)
        self.assertAlmostEqual(_val(item, 2), 62_871_002.0,    delta=1)
        self.assertAlmostEqual(_val(item, 3), 1_744_472_878.0, delta=1)

    # ------------------------------------------------------------------
    # FLUX – tableau des flux de trésorerie
    # ------------------------------------------------------------------

    def test_flux_refs_present(self):
        refs = {item.ref for item in self.flux.items}
        for ref in ["FI", "FJ", "FM", "FN", "FQ"]:
            self.assertIn(ref, refs, f"Ref FLUX '{ref}' non trouvée")

    def test_flux_FI_cessions_immo(self):
        item = _find_item(self.flux.items, "FI")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 2), 47_580_000.0, delta=1)
        self.assertAlmostEqual(_val(item, 3), 1_150_000.0,  delta=1)

    def test_flux_FJ_cessions_financieres(self):
        item = _find_item(self.flux.items, "FJ")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 2), 271_294_724.0, delta=1)
        self.assertAlmostEqual(_val(item, 3), 2_590_000.0,   delta=1)

    def test_flux_FN_dividendes(self):
        item = _find_item(self.flux.items, "FN")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 2), -370_919_940.0, delta=1)
        self.assertAlmostEqual(_val(item, 3), -13_301_480.0,  delta=1)

    def test_flux_FQ_remboursements(self):
        item = _find_item(self.flux.items, "FQ")
        self.assertIsNotNone(item)
        self.assertAlmostEqual(_val(item, 2), -522_464_369.0, delta=1)
        self.assertAlmostEqual(_val(item, 3), -962_295_426.0, delta=1)

    # ------------------------------------------------------------------
    # Ratios financiers dérivés (calculs à partir des données extraites)
    # ------------------------------------------------------------------

    def test_ratio_autonomie_financiere(self):
        """Capitaux propres / Total passif > 0 pour toutes les années."""
        cp = _find_item(self.passif.items, "CP")
        dz = _find_item(self.passif.items, "DZ")
        self.assertIsNotNone(cp)
        self.assertIsNotNone(dz)
        for offset in range(1, 4):  # 2021-2023 (2020 = 0 dans les données)
            ratio = _val(cp, offset) / _val(dz, offset)
            self.assertGreater(ratio, 0,
                msg=f"Ratio autonomie financière négatif à year_offset={offset}")

    def test_ratio_rentabilite_nette(self):
        """Résultat net / Chiffre d'affaires."""
        xi = _find_item(self.cr.items, "XI")
        xb = _find_item(self.cr.items, "XB")
        self.assertIsNotNone(xi)
        self.assertIsNotNone(xb)
        for offset in range(1, 4):
            ratio = _val(xi, offset) / _val(xb, offset)
            # Ratio peut être faible mais doit être calculable
            self.assertIsInstance(ratio, float)

    def test_ratio_liquidite_tresorerie(self):
        """Trésorerie Actif > 0 pour toutes les périodes disponibles."""
        bt = _find_item(self.actif.items, "BT")
        self.assertIsNotNone(bt)
        for offset in range(1, 4):
            v = _val(bt, offset)
            if v is not None:
                self.assertGreater(v, 0,
                    msg=f"Trésorerie-Actif négative à year_offset={offset}")


if __name__ == "__main__":
    unittest.main(verbosity=2)