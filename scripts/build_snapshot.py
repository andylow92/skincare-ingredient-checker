"""Rebuild the public snapshot from cited inputs, never from an older database.

Usage: python3 -I -B scripts/build_snapshot.py DIRECTORY > candidate.json
See DATA.md for the required English XHTML editions. No network access.
"""

import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


DIGESTS = {
    '32025D1175': '11000119ab7aec1be8e94ead69e4e37516130ea27fda3f1b5ac500f34ffe6546',
    '32006D0257': 'acd1f773311afa7eb5191d26f58bf65ffbeffe30eb1a0ba3dd5bd3162211f4dd',
    '32009R1223': '858298b0649bd04c96565e92c5db593d8c88ed9b67f96f91189c2b194a1efec8',
    '32023R1545': '26f767f196826cd364d8096717a016354548c26a5fd5813b493d0ae0ce4dd6ba',
}
EU = 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:'
COSMETICS = '32009R1223'
# Display spellings for a curated real-world skincare subset. Every name must match the numbered glossary.
NAMES = '''
1,2-Hexanediol|3-O-Ethyl Ascorbic Acid|4-Butylresorcinol|4-Methylbenzylidene Camphor|4-t-Butylcyclohexanol
Abies Sibirica Oil|Acacia Senegal Gum|Acer Saccharum Extract|Acetic Acid|Acetyl Glucosamine|Acetyl Hexapeptide-8
Acetyl Octapeptide-3|Acetyl Tetrapeptide-15|Acrylates Copolymer|Acrylates/Ammonium Methacrylate Copolymer
Acrylates/Beheneth-25 Methacrylate Copolymer|Acrylates/C10-30 Alkyl Acrylate Crosspolymer
Acrylates/Palmeth-25 Acrylate Copolymer|Acrylates/Steareth-20 Methacrylate Copolymer|Adansonia Digitata Seed Oil
Adenosine|Ahnfeltiopsis Concinna Extract|Alanine|Alcohol|Alcohol Denat.|Algin|Allantoin
Aloe Barbadensis Leaf Extract|Aloe Barbadensis Leaf Juice|Aloe Barbadensis Leaf Juice Powder
Aloe Barbadensis Leaf Water|Alpha-Arbutin|Althaea Officinalis Root Extract|Alumina|Aluminum Chlorohydrate
Aluminum Hydroxide|Aluminum Starch Octenylsuccinate|Aminomethyl Propanol|Ammonia|Ammonium Acryloyldimethyltaurate/VP Copolymer
Ammonium Laureth Sulfate|Ammonium Lauryl Sulfate|Ammonium Polyacryloyldimethyl Taurate|Amodimethicone
Angelica Acutiloba Root Extract|Anhydroxylitol|Anthemis Nobilis Flower Oil|Aqua|Arachidic Acid|Arachidyl Alcohol
Arachidyl Glucoside|Arbutin|Argania Spinosa Kernel Oil|Arginine|Artemisia Princeps Leaf Extract
Artemisia Vulgaris Extract|Ascorbic Acid|Ascorbyl Glucoside|Ascorbyl Methylsilanol Pectinate|Ascorbyl Palmitate
Ascorbyl Tetraisopalmitate|Asiatic Acid|Asiaticoside|Asparagine|Aspartic Acid|Aspergillus Ferment|Astaxanthin
Astrocaryum Murumuru Seed Butter|Avena Sativa Kernel Extract|Avena Sativa Kernel Flour|Avena Sativa Kernel Oil
Azelaic Acid|Bacillus/Soybean Ferment Extract|Bakuchiol|Barium Sulfate|Batyl Alcohol|Beeswax|Beheneth-25
Behenic Acid|Behentrimonium Chloride|Behentrimonium Methosulfate|Behenyl Alcohol|Bellis Perennis Flower Extract
Bentonite|Benzalkonium Chloride|Benzethonium Chloride|Benzoic Acid|Benzophenone-3|Benzophenone-4|Benzophenone-5
Benzophenone-8|Benzophenone-9|Benzoyl Peroxide|Benzylparaben|Bertholletia Excelsa Seed Oil|Beta-Carotene
Beta-Glucan|Beta-Sitosterol|Betaine|Betaine Salicylate|BHA|BHT|Bifida Ferment Filtrate|Bifida Ferment Lysate
Biosaccharide Gum-1|Biosaccharide Gum-4|Biotin|Bis-Diglyceryl Polyacyladipate-2
Bis-Ethylhexyloxyphenol Methoxyphenyl Triazine|Bis-PEG-18 Methyl Ether Dimethyl Silane|Bisabolol
Borago Officinalis Seed Oil|Boron Nitride|Boswellia Carterii Oil|Brassica Campestris Seed Oil
Bupleurum Falcatum Root Extract|Butane|Butoxydiglycol|Butyl Methoxydibenzoylmethane|Butylene Glycol
Butylene Glycol Dicaprylate/Dicaprate|Butyloctyl Salicylate|Butylparaben|Butylphenyl Methylpropional
Butyrospermum Parkii Butter|C12-15 Alkyl Benzoate|C12-15 Alkyl Lactate|C12-16 Alcohols|C12-20 Alkyl Glucoside
C13-14 Alkane|C13-14 Isoparaffin|C13-15 Alkane|C14-22 Alcohols|C15-19 Alkane|C20-22 Alcohols
C20-22 Alkyl Phosphate|C30-45 Alkyl Cetearyl Dimethicone Crosspolymer|C30-45 Alkyl Dimethicone
Caesalpinia Spinosa Gum|Caffeine|Calcium Aluminum Borosilicate|Calcium Carbonate|Calcium Chloride
Calcium Disodium EDTA|Calcium Gluconate|Calcium Pantothenate|Calcium Sodium Borosilicate
Calendula Officinalis Flower Extract|Calophyllum Inophyllum Seed Oil|Camellia Japonica Seed Oil
Camellia Oleifera Leaf Extract|Camellia Oleifera Seed Oil|Camellia Sinensis Leaf Extract
Camellia Sinensis Leaf Water|Cannabis Sativa Seed Oil|Canola Oil|Capric Acid|Capryl/Capramidopropyl Betaine
Caprylhydroxamic Acid|Caprylic Acid|Caprylic/Capric Triglyceride|Caprylic/Capric/Myristic/Stearic Triglyceride
Capryloyl Glycine|Capryloyl Salicylic Acid|Caprylyl Caprylate/Caprate|Caprylyl Glycol|Caprylyl Methicone
Caprylyl/Capryl Glucoside|Caramel|Carbomer|Carnosine|Carrageenan|Carthamus Tinctorius Seed Oil
Cedrus Atlantica Bark Oil|Cedrus Atlantica Wood Oil|Cellulose|Cellulose Gum|Centaurea Cyanus Flower Water
Centella Asiatica Extract|Centella Asiatica Leaf Extract|Centella Asiatica Root Extract|Cera Alba
Cera Microcristallina|Ceramide 1|Ceramide 3|Ceramide 6 II|Ceramide AP|Ceramide AS|Ceramide EOP|Ceramide EOS
Ceramide NG|Ceramide NP|Ceramide NS|Ceresin|Ceteareth-12|Ceteareth-20|Ceteareth-25|Ceteareth-6|Cetearyl Alcohol
Cetearyl Ethylhexanoate|Cetearyl Glucoside|Cetearyl Isononanoate|Cetearyl Olivate|Ceteth-10|Ceteth-2|Ceteth-20
Cetrimonium Bromide|Cetrimonium Chloride|Cetyl Alcohol|Cetyl Dimethicone|Cetyl Esters|Cetyl Ethylhexanoate
Cetyl Lactate|Cetyl PEG/PPG-10/1 Dimethicone|Cetyl Palmitate|Cetyl Ricinoleate|Chamomilla Recutita Flower Extract
Chamomilla Recutita Flower Oil|Charcoal Powder|Chlorhexidine Digluconate|Chlorphenesin|Cholesterol
Chondrus Crispus Extract|Chrysanthemum Parthenium Extract|Chrysanthemum Parthenium Flower/Leaf/Stem Juice
CI 14700|CI 15850|CI 15985|CI 16035|CI 17200|CI 19140|CI 42090|CI 45410|CI 60730|CI 61570|CI 75470|CI 77007
CI 77163|CI 77266|CI 77288|CI 77491|CI 77492|CI 77499|CI 77510|CI 77742|CI 77891|CI 77947|Citric Acid|Citrulline
Citrus Aurantifolia Oil|Citrus Aurantium Dulcis Fruit Extract|Citrus Grandis Peel Oil|Citrus Limon Fruit Extract
Citrus Nobilis Peel Oil|Citrus Paradisi Peel Oil|Citrus Reticulata Peel Oil|Climbazole|Coal Tar|Cocamide DEA
Cocamide MEA|Cocamide MIPA|Cocamidopropyl Betaine|Cocamidopropyl Dimethylamine|Cocamidopropyl Hydroxysultaine
Coco-Betaine|Coco-Caprylate|Coco-Caprylate/Caprate|Coco-Glucoside|Cocos Nucifera Fruit Extract
Cocos Nucifera Oil|Coffea Arabica Seed Extract|Colloidal Oatmeal|Colloidal Sulfur|Copernicia Cerifera Cera
Copper Gluconate|Copper Sulfate|Copper Tripeptide-1|Coriandrum Sativum Fruit Oil|Corylus Avellana Seed Oil
Crambe Abyssinica Seed Oil|Creatine|Cucumis Sativus Fruit Extract|Cupressus Sempervirens Oil
Curcuma Longa Root Extract|Cyamopsis Tetragonoloba Gum|Cyanocobalamin|Cyclohexasiloxane|Cyclomethicone
Cyclopentasiloxane|Cyclotetrasiloxane|Cysteine|Decyl Glucoside|Dehydroacetic Acid|Dehydroxanthan Gum|Dextrin
Di-C12-13 Alkyl Malate|Diazolidinyl Urea|Dibutyl Adipate|Dibutyl Phthalate|Dicaprylyl Carbonate
Dicaprylyl Ether|Diethanolamine|Diethyl Phthalate|Diethylamino Hydroxybenzoyl Hexyl Benzoate
Diethylhexyl 2,6-Naphthalate|Diethylhexyl Butamido Triazone|Diethylhexyl Phthalate|Diglycerin|Diisopropyl Adipate
Diisopropyl Sebacate|Diisostearyl Malate|Dimethicone|Dimethicone Crosspolymer
Dimethicone/Bis-Isobutyl PPG-20 Crosspolymer|Dimethicone/PEG-10/15 Crosspolymer
Dimethicone/Vinyl Dimethicone Crosspolymer|Dimethiconol|Dimethyl Isosorbide|Dimethyl Sulfone
Dipeptide Diaminobutyroyl Benzylamide Diacetate|Diphenylsiloxy Phenyl Trimethicone|Dipotassium Glycyrrhizate
Dipotassium Phosphate|Dipropylene Glycol|Disiloxane|Disodium Cocoamphodiacetate|Disodium Cocoyl Glutamate
Disodium EDTA|Disodium Laureth Sulfosuccinate|Disodium Lauryl Sulfosuccinate
Disodium Phenyl Dibenzimidazole Tetrasulfonate|Disodium Phosphate|Disteardimonium Hectorite|DMDM Hydantoin
Dodecane|Drometrizole Trisiloxane|Echinacea Purpurea Extract|Ectoin|EDTA|Elaeis Guineensis Oil
Elettaria Cardamomum Seed Oil|Epigallocatechin Gallate|Epilobium Angustifolium Flower/Leaf/Stem Extract
Ergothioneine|Erythritol|Ethanolamine|Ethoxydiglycol|Ethyl Hexanediol|Ethylhexyl Cocoate
Ethylhexyl Dimethyl PABA|Ethylhexyl Hydroxystearate|Ethylhexyl Isononanoate|Ethylhexyl Methoxycinnamate
Ethylhexyl Methoxycrylene|Ethylhexyl Palmitate|Ethylhexyl Pelargonate|Ethylhexyl Salicylate
Ethylhexyl Stearate|Ethylhexyl Triazone|Ethylhexylglycerin|Ethylparaben|Etidronic Acid|Euphorbia Cerifera Cera
Ferulic Acid|Foeniculum Vulgare Oil|Folic Acid|Formaldehyde|Fructooligosaccharides|Fructose
Fucus Vesiculosus Extract|Galactomyces Ferment Filtrate|Garcinia Indica Seed Butter|Gellan Gum
Ginkgo Biloba Leaf Extract|Glabridin|Gluconic Acid|Gluconolactone|Glucosamine HCl|Glucose|Glutamic Acid
Glutamine|Glutathione|Glycereth-26|Glycerin|Glyceryl Acrylate/Acrylic Acid Copolymer|Glyceryl Behenate|Glyceryl Caprylate
Glyceryl Dibehenate|Glyceryl Laurate|Glyceryl Linoleate|Glyceryl Oleate|Glyceryl Palmitate|Glyceryl Rosinate|Glyceryl Stearate
Glyceryl Stearate Citrate|Glyceryl Stearate SE|Glyceryl Undecylenate|Glycine|Glycine Max Oil|Glycine Soja Extract
Glycine Soja Germ Extract|Glycine Soja Oil|Glycogen|Glycol|Glycol Distearate|Glycol Palmitate|Glycolic Acid|Glycosaminoglycans
Glycyrrhetinic Acid|Glycyrrhiza Glabra Root Extract|Gossypium Herbaceum Seed Oil
Guaiazulene|Guar Hydroxypropyltrimonium Chloride|Hamamelis Virginiana Leaf Extract|Hamamelis Virginiana Water
Hectorite|Helianthus Annuus Seed Cera|Helianthus Annuus Seed Oil|Heptyl Undecylenate|Hexapeptide-9|Hexetidine
Hexyl Nicotinate|Hexylene Glycol|Hexylresorcinol|Hibiscus Sabdariffa Flower Extract|Hippophae Rhamnoides Fruit Oil
Hippophae Rhamnoides Oil|Histidine|Homosalate|Honey Extract|Houttuynia Cordata Extract|Hyaluronic Acid
Hydrated Silica|Hydrogen Peroxide|Hydrogenated Castor Oil|Hydrogenated Coco-Glycerides|Hydrogenated Jojoba Oil
Hydrogenated Lecithin|Hydrogenated Olive Oil|Hydrogenated Palm Glycerides|Hydrogenated Palm Kernel Glycerides
Hydrogenated Poly(C6-14 Olefin)|Hydrogenated Polydecene|Hydrogenated Polyisobutene|Hydrogenated Rapeseed Oil
Hydrogenated Shea Butter|Hydrogenated Soybean Oil|Hydrogenated Sweet Almond Oil|Hydrogenated Vegetable Oil
Hydrolyzed Collagen|Hydrolyzed Elastin|Hydrolyzed Hyaluronic Acid|Hydrolyzed Keratin|Hydrolyzed Rice Protein
Hydrolyzed Silk|Hydrolyzed Sodium Hyaluronate|Hydrolyzed Soy Protein|Hydrolyzed Wheat Protein|Hydroquinone
Hydroxyacetophenone|Hydroxyethyl Acrylate/Sodium Acryloyldimethyl Taurate Copolymer|Hydroxyethyl Urea
Hydroxyethylcellulose|Hydroxypalmitoyl Sphinganine|Hydroxypinacolone Retinoate|Hydroxyproline
Hydroxypropyl Bispalmitamide MEA|Hydroxypropyl Methylcellulose|Hydroxypropylcellulose
Hydroxypropyltrimonium Hyaluronate|Hydroxystearic Acid|Imidazolidinyl Urea|Inositol|Iodopropynyl Butylcarbamate
Isoamyl p-Methoxycinnamate|Isobutane|Isobutylamido Thiazolyl Resorcinol|Isobutylparaben|Isoceteth-20
Isodecyl Neopentanoate|Isododecane|Isohexadecane|Isoleucine|Isononyl Isononanoate|Isopentyldiol
Isopropyl Alcohol|Isopropyl Isostearate|Isopropyl Laurate|Isopropyl Myristate|Isopropyl Palmitate
Isopropylparaben|Isostearic Acid|Isostearyl Alcohol|Isotridecyl Isononanoate|Jojoba Esters
Juglans Regia Seed Oil|Kaolin|Kojic Acid|Kojic Dipalmitate|Lactic Acid|Lactobacillus Ferment
Lactobacillus Ferment Lysate|Lactobacillus/Pumpkin Ferment Extract|Lactobacillus/Rice Ferment|Lactobionic Acid
Lactose|Laminaria Digitata Extract|Laminaria Ochroleuca Extract|Lanolin|Lanolin Alcohol|Laureth-23|Laureth-4
Laureth-7|Laureth-9|Lauric Acid|Lauryl Alcohol|Lauryl Betaine|Lauryl Glucoside|Lauryl Hydroxysultaine
Lauryl PEG-10 Tris(Trimethylsiloxy)silylethyl Dimethicone|Lauryl PEG-9 Polydimethylsiloxyethyl Dimethicone
Lead Acetate|Lecithin|Leucine|Levulinic Acid|Limnanthes Alba Seed Oil|Linoleic Acid|Linolenic Acid
Linum Usitatissimum Seed Oil|Litsea Cubeba Fruit Oil|Lycopene|Lysine|Lysolecithin
Macadamia Integrifolia Seed Oil|Macadamia Ternifolia Seed Oil|Macrocystis Pyrifera Extract|Madecassic Acid
Madecassoside|Magnesium Aluminum Silicate|Magnesium Ascorbyl Phosphate|Magnesium Aspartate|Magnesium Chloride
Magnesium Sulfate|Malachite Extract|Malic Acid|Maltodextrin|Maltose|Malva Sylvestris Extract|Mandelic Acid|Manganese Gluconate
Mangifera Indica Seed Butter|Mannitol|Mel|Melaleuca Alternifolia Leaf Oil|Melia Azadirachta Flower Extract
Melia Azadirachta Leaf Extract|Mentha Arvensis Leaf Oil|Menthyl Anthranilate|Methionine
Methoxypropylamino Cyclohexenylidene Ethoxyethylcyanoacetate|Methyl Gluceth-10|Methyl Gluceth-20
Methyl Glucose Sesquistearate|Methyl Trimethicone|Methylchloroisothiazolinone
Methylene Bis-Benzotriazolyl Tetramethylbutylphenol|Methylisothiazolinone|Methylparaben|Methylpropanediol|Mica
Microcrystalline Cellulose|Microcrystalline Wax|Monascus/Rice Ferment|Montmorillonite
Moringa Oleifera Seed Oil|Morus Alba Root Extract|Myristic Acid|Myristyl Alcohol|Myristyl Lactate
Myristyl Myristate|Myrtrimonium Bromide|Nelumbo Nucifera Flower Extract|Neopentyl Glycol Dicaprate
Neopentyl Glycol Diethylhexanoate|Neopentyl Glycol Diheptanoate|Niacin|Niacinamide|Nigella Sativa Seed Oil
Nylon-12|Nymphaea Alba Flower Extract|o-Cymen-5-ol|Octocrylene|Octyldodecanol|Octyldodecyl Myristate
Octyldodecyl Neopentanoate|Octyldodecyl Stearoyl Stearate|Oenothera Biennis Oil|Olea Europaea Fruit Oil
Olea Europaea Husk Oil|Oleic Acid|Oleth-10|Oleth-20|Oleth-3 Phosphate|Oleyl Alcohol|Oligopeptide-1|Olus Oil
Ophiopogon Japonicus Root Extract|Opuntia Ficus-Indica Stem Extract|Orbignya Oleifera Seed Oil
Origanum Vulgare Oil|Ornithine|Oryza Sativa Bran Cera|Oryza Sativa Bran Extract|Oryza Sativa Bran Oil
Oryza Sativa Extract|Oryza Sativa Germ Extract|Oryza Sativa Starch|Ozokerite|p-Anisic Acid|p-Phenylenediamine
Paeonia Suffruticosa Root Extract|Palmitic Acid|Palmitoyl Hexapeptide-12|Palmitoyl Pentapeptide-4
Palmitoyl Tetrapeptide-7|Palmitoyl Tripeptide-1|Palmitoyl Tripeptide-38|Palmitoyl Tripeptide-5
Panax Ginseng Root Extract|Panax Ginseng Root Water|Panthenol|Pantolactone|Pantothenic Acid|Paraffin
Paraffinum Liquidum|Parfum|Passiflora Edulis Seed Oil|PCA|PEG-10 Dimethicone|PEG-100|PEG-100 Stearate
PEG-12 Dimethicone|PEG-120 Methyl Glucose Dioleate|PEG-150|PEG-150 Distearate
PEG-150 Pentaerythrityl Tetrastearate|PEG-20 Glyceryl Triisostearate|PEG-20 Stearate
PEG-30 Dipolyhydroxystearate|PEG-30 Stearate|PEG-32|PEG-40|PEG-40 Hydrogenated Castor Oil|PEG-40 Stearate
PEG-6|PEG-6 Caprylic/Capric Glycerides|PEG-60 Hydrogenated Castor Oil|PEG-7 Glyceryl Cocoate
PEG-7 Trimethylolpropane Coconut Ether|PEG-75|PEG-75 Stearate|PEG-8|PEG-8 Stearate|PEG-80 Sorbitan Laurate
PEG-9 Polydimethylsiloxyethyl Dimethicone|PEG/PPG-18/18 Dimethicone|Pelargonium Graveolens Oil
Pentaerythrityl Distearate|Pentaerythrityl Tetra-di-t-butyl Hydroxyhydrocinnamate
Pentaerythrityl Tetraethylhexanoate|Pentaerythrityl Tetraisostearate|Pentasodium Pentetate|Pentylene Glycol
Perilla Ocymoides Seed Extract|Perlite|Persea Gratissima Oil|Petrolatum|Phenethyl Alcohol|Phenoxyethanol
Phenyl Trimethicone|Phenylalanine|Phenylbenzimidazole Sulfonic Acid|Phenylethyl Resorcinol|Phenylparaben
Phloretin|Phospholipids|Phytic Acid|Phytosphingosine|Phytosterols|Phytosteryl Macadamiate
Phytosteryl/Octyldodecyl Lauroyl Glutamate|Pinus Sylvestris Leaf Oil|Piper Nigrum Fruit Oil|Piroctone Olamine
Plukenetia Volubilis Seed Oil|Poloxamer 184|Poloxamer 188|Poloxamer 407|Poly C10-30 Alkyl Acrylate
Polyacrylamide|Polyacrylate Crosspolymer-6|Polyacrylate-13|Polyaminopropyl Biguanide|Polyglutamic Acid
Polyglycerin-3|Polyglycerin-6|Polyglyceryl-10 Caprylate/Caprate|Polyglyceryl-10 Laurate
Polyglyceryl-10 Myristate|Polyglyceryl-10 Oleate|Polyglyceryl-10 Stearate|Polyglyceryl-2 Dipolyhydroxystearate
Polyglyceryl-2 Triisostearate|Polyglyceryl-3 Beeswax|Polyglyceryl-3 Diisostearate|Polyglyceryl-3 Distearate
Polyglyceryl-3 Methylglucose Distearate|Polyglyceryl-3 Polyricinoleate|Polyglyceryl-4 Caprate
Polyglyceryl-4 Isostearate|Polyglyceryl-4 Laurate|Polyglyceryl-4 Oleate|Polyglyceryl-6 Caprylate
Polyglyceryl-6 Distearate|Polygonum Cuspidatum Root Extract|Polyhydroxystearic Acid|Polyisobutene
Polymethyl Methacrylate|Polymethylsilsesquioxane|Polyquaternium-10|Polyquaternium-51|Polyquaternium-7
Polysilicone-11|Polysilicone-15|Polysorbate 20|Polysorbate 40|Polysorbate 60|Polysorbate 80|Polysorbate 85
Portulaca Oleracea Extract|Potassium Azeloyl Diglycinate|Potassium Carbonate|Potassium Cetyl Phosphate
Potassium Chloride|Potassium Citrate|Potassium Cocoate|Potassium Cocoyl Glycinate|Potassium Hyaluronate
Potassium Hydroxide|Potassium Laurate|Potassium Myristate|Potassium Olivoyl Hydrolyzed Oat Protein
Potassium Palmitate|Potassium Phosphate|Potassium Sorbate|Potassium Stearate|PPG-14 Butyl Ether
PPG-26-Buteth-26|Proline|Propanediol|Propane|Propolis Extract|Propylene Carbonate|Propylene Glycol
Propylene Glycol Dicaprylate/Dicaprate|Propylheptyl Caprylate|Propylparaben|Prunus Amygdalus Dulcis Oil
Prunus Armeniaca Kernel Oil|Prunus Persica Kernel Oil|Pseudoalteromonas Ferment Extract|Pullulan
Punica Granatum Fruit Extract|Punica Granatum Seed Oil|PVP|Pyridoxine HCl|Pyruvic Acid|Quaternium-15
Resorcinol|Resveratrol|Retinal|Retinol|Retinyl Acetate|Retinyl Linoleate|Retinyl Palmitate|Retinyl Propionate
Retinyl Retinoate|Rhamnose|Riboflavin|Ribes Nigrum Seed Oil|Ricinoleic Acid|Ricinus Communis Seed Oil
Rosa Canina Fruit Oil|Rosa Damascena Flower Water|Rosa Moschata Seed Oil|Rosa Rubiginosa Seed Oil
Rosmarinus Officinalis Leaf Extract|Rosmarinus Officinalis Leaf Oil|Royal Jelly Extract|Rubus Idaeus Seed Oil
Saccharide Isomerate|Saccharomyces Ferment Filtrate|Saccharomyces/Rice Ferment Filtrate
Saccharum Officinarum Extract|Salicylic Acid|Salix Alba Bark Extract|Salvia Officinalis Oil|Salvia Sclarea Oil
Sclerocarya Birrea Seed Oil|Sclerotium Gum|Scutellaria Baicalensis Root Extract|SD Alcohol 40-B
Selenium Sulfide|Serine|Sesamum Indicum Seed Oil|sh-Oligopeptide-1|Shea Butter Ethyl Esters
Shorea Stenoptera Seed Butter|Silica|Silica Dimethyl Silylate|Silica Silylate|Silver Citrate
Silybum Marianum Seed Extract|Simethicone|Simmondsia Chinensis Seed Oil|Simmondsia Chinensis Seed Wax
Snail Secretion Filtrate|Sodium Acetylated Hyaluronate|Sodium Acrylate/Sodium Acryloyldimethyl Taurate Copolymer
Sodium Acrylates Copolymer|Sodium Anisate|Sodium Ascorbate|Sodium Ascorbyl Phosphate|Sodium Babassuamphoacetate
Sodium Benzoate|Sodium Bicarbonate|Sodium Bisulfite|Sodium C14-16 Olefin Sulfonate|Sodium Carbonate
Sodium Cetearyl Sulfate|Sodium Chloride|Sodium Chondroitin Sulfate|Sodium Citrate|Sodium Coco-Sulfate
Sodium Cocoamphoacetate|Sodium Cocoate|Sodium Cocoyl Alaninate|Sodium Cocoyl Apple Amino Acids
Sodium Cocoyl Glutamate|Sodium Cocoyl Glycinate|Sodium Cocoyl Hydrolyzed Wheat Protein|Sodium Cocoyl Isethionate
Sodium Dehydroacetate|Sodium Gluconate|Sodium Guaiazulene Sulfonate|Sodium Hyaluronate
Sodium Hyaluronate Crosspolymer|Sodium Hydrosulfite|Sodium Hydroxide|Sodium Hydroxymethylglycinate
Sodium Isethionate|Sodium Lactate|Sodium Laurate|Sodium Laureth Sulfate|Sodium Lauroamphoacetate
Sodium Lauroyl Glutamate|Sodium Lauroyl Lactylate|Sodium Lauroyl Methyl Isethionate
Sodium Lauroyl Oat Amino Acids|Sodium Lauroyl Sarcosinate|Sodium Lauryl Sulfate|Sodium Levulinate
Sodium Metabisulfite|Sodium Methyl Cocoyl Taurate|Sodium Methyl Oleoyl Taurate|Sodium Myreth Sulfate
Sodium Myristate|Sodium Olivoyl Glutamate|Sodium Palm Kernelate|Sodium Palmate|Sodium Palmitate|Sodium PCA
Sodium Phosphate|Sodium Phytate|Sodium Polyacrylate|Sodium Polyacryloyldimethyl Taurate|Sodium Polyglutamate
Sodium Stearate|Sodium Stearoyl Glutamate|Sodium Stearoyl Lactylate|Sodium Sulfate|Sodium Sulfite
Sodium Trideceth Sulfate|Soluble Collagen|Sorbic Acid|Sorbitan Isostearate|Sorbitan Laurate|Sorbitan Oleate
Sorbitan Olivate|Sorbitan Palmitate|Sorbitan Sesquioleate|Sorbitan Stearate|Sorbitan Trioleate|Sorbitol
Sphingolipids|Spirulina Platensis Extract|Squalane|Squalene|Stearalkonium Hectorite|Stearamidopropyl Dimethylamine
Steareth-2|Steareth-20|Steareth-21|Stearic Acid|Stearoxy Dimethicone|Stearyl Alcohol|Stearyl Caprylate
Stearyl Dimethicone|Stearyl Glycyrrhetinate|Stearyl Heptanoate|Styrene/Acrylates Copolymer|Sucrose
Sucrose Cocoate|Sucrose Distearate|Sucrose Polystearate|Sucrose Stearate|Sulfur|Superoxide Dismutase
Symphytum Officinale Leaf Extract|Synthetic Beeswax|Synthetic Fluorphlogopite|Synthetic Wax|T-Butyl Alcohol|Talc
Tamarindus Indica Seed Gum|Tapioca Starch|Tartaric Acid|Tasmannia Lanceolata Fruit/Leaf Extract|Taurine
Terephthalylidene Dicamphor Sulfonic Acid|Tetrahexyldecyl Ascorbate|Tetrapeptide-21|Tetrasodium EDTA
Tetrasodium Etidronate|Tetrasodium Glutamate Diacetate|Theobroma Cacao Extract|Theobroma Cacao Seed Butter
Theobroma Grandiflorum Seed Butter|Thiamine HCl|Thioctic Acid|Threonine|Thymus Vulgaris Oil|Tin Oxide
Titanium Dioxide|Tocopherol|Tocopheryl Acetate|Tocotrienols|Toluene|Tranexamic Acid|Trehalose
Tremella Fuciformis Sporocarp Extract|Tribehenin|Triclocarban|Triclosan|Tridecane|Trideceth-10|Trideceth-6
Trideceth-9|Tridecyl Salicylate|Tridecyl Trimellitate|Triethanolamine|Triethoxycaprylylsilane|Triethylhexanoin
Trimethylolpropane Triisostearate|Trimethylsiloxysilicate|Trioctyldodecyl Citrate|Tripeptide-1
Tris-Biphenyl Triazine|Trisiloxane|Trisodium Ethylenediamine Disuccinate|Triticum Vulgare Germ Oil
Triticum Vulgare Starch|Tromethamine|Tryptophan|Tyrosine|Ubiquinone|Undecane|Undecylenoyl Glycine
Undecylenoyl Phenylalanine|Urea|Vaccinium Myrtillus Fruit Extract|Valine|Vetiveria Zizanoides Root Oil
Vinyl Dimethicone|Vinyl Dimethicone/Methicone Silsesquioxane Crosspolymer|Vitis Vinifera Fruit Water
Vitis Vinifera Seed Extract|Vitis Vinifera Seed Oil|VP/Eicosene Copolymer|VP/Hexadecene Copolymer
VP/VA Copolymer|Xanthan Gum|Xylitol|Xylitylglucoside|Zea Mays Oil|Zea Mays Starch|Zinc Gluconate|Zinc Oxide|Zinc PCA
Zinc Pyrithione|Zinc Sulfate|Zingiber Officinale Root Extract|Zingiber Officinale Root Oil
'''
# Additional label spellings and query shortcuts. Lists are candidates, never synonyms.
SHORTCUTS = {
    'fragrance': 'parfum', 'mi': 'methylisothiazolinone', 'mci': 'methylchloroisothiazolinone',
    'sls': 'sodium_lauryl_sulfate', 'sles': 'sodium_laureth_sulfate', 'sci': 'sodium_cocoyl_isethionate',
    'shea_butter': 'butyrospermum_parkii_butter', 'coconut_oil': 'cocos_nucifera_oil',
    'grapeseed_oil': 'vitis_vinifera_seed_oil', 'argan_oil': 'argania_spinosa_kernel_oil',
    'sunflower_seed_oil': 'helianthus_annuus_seed_oil', 'soybean_oil': 'glycine_soja_oil',
    'avocado_oil': 'persea_gratissima_oil', 'jojoba_oil': 'simmondsia_chinensis_seed_oil',
    'sweet_almond_oil': 'prunus_amygdalus_dulcis_oil', 'olive_oil': 'olea_europaea_fruit_oil',
    'castor_oil': 'ricinus_communis_seed_oil', 'marula_oil': 'sclerocarya_birrea_seed_oil',
    'tea_tree_oil': 'melaleuca_alternifolia_leaf_oil', 'peppermint_oil': 'mentha_piperita_oil',
    'eucalyptus_oil': 'eucalyptus_globulus_leaf_oil', 'rosemary_oil': 'rosmarinus_officinalis_leaf_oil',
    'bergamot_oil': 'citrus_aurantium_bergamia_peel_oil', 'sweet_orange_oil': 'citrus_aurantium_dulcis_peel_oil',
    'lemon_peel_oil': 'citrus_limon_peel_oil', 'cocoa_butter': 'theobroma_cacao_seed_butter',
    'mango_butter': 'mangifera_indica_seed_butter', 'carnauba_wax': 'copernicia_cerifera_cera',
    'candelilla_wax': 'euphorbia_cerifera_cera', 'green_tea_extract': 'camellia_sinensis_leaf_extract',
    'licorice_root_extract': 'glycyrrhiza_glabra_root_extract', 'snail_mucin': 'snail_secretion_filtrate',
    'parfum_fragrance': 'parfum', 'fragrance_parfum': 'parfum', 'parfum_aroma': 'parfum',
    'aroma': 'parfum', 'perfume': 'parfum', 'natural_fragrance': 'parfum', 'fragrance_blend': 'parfum',
    'aqua_water': 'aqua', 'water_aqua': 'aqua', 'aqua_water_eau': 'aqua', 'water_aqua_eau': 'aqua',
    'purified_water': 'aqua', 'deionized_water': 'aqua', 'demineralized_water': 'aqua', 'eau': 'aqua',
    'glycerine': 'glycerin', 'l_ascorbic_acid': 'ascorbic_acid', 'd_panthenol': 'panthenol',
    'dl_panthenol': 'panthenol', 'provitamin_b5': 'panthenol', 'pro_vitamin_b5': 'panthenol',
    'vitamin_b3': 'niacinamide', 'vitamin_b5': 'panthenol', 'retinaldehyde': 'retinal',
    'all_trans_retinol': 'retinol', 'alpha_lipoic_acid': 'thioctic_acid', 'coenzyme_q10': 'ubiquinone',
    'coq10': 'ubiquinone', 'egcg': 'epigallocatechin_gallate', 'n_acetyl_glucosamine': 'acetyl_glucosamine',
    'thiamidol': 'isobutylamido_thiazolyl_resorcinol', 'd_limonene': 'limonene',
    'alpha_tocopherol': 'tocopherol', 'dl_alpha_tocopherol': 'tocopherol',
    'white_petrolatum': 'petrolatum', 'soft_paraffin': 'petrolatum',
    'liquid_paraffin': 'paraffinum_liquidum', 'denatured_alcohol': 'alcohol_denat',
    'ethanol': 'alcohol', 'ethyl_alcohol': 'alcohol', 'isopropanol': 'isopropyl_alcohol',
    'oxybenzone': 'benzophenone_3', 'sulisobenzone': 'benzophenone_4',
    'octinoxate': 'ethylhexyl_methoxycinnamate', 'octyl_methoxycinnamate': 'ethylhexyl_methoxycinnamate',
    'octisalate': 'ethylhexyl_salicylate', 'octyl_salicylate': 'ethylhexyl_salicylate',
    'octyl_triazone': 'ethylhexyl_triazone', 'ensulizole': 'phenylbenzimidazole_sulfonic_acid',
    'bemotrizinol': 'bis_ethylhexyloxyphenol_methoxyphenyl_triazine',
    'bisoctrizole': 'methylene_bis_benzotriazolyl_tetramethylbutylphenol',
    'ecamsule': 'terephthalylidene_dicamphor_sulfonic_acid',
    'padimate_o': 'ethylhexyl_dimethyl_paba', 'amiloxate': 'isoamyl_p_methoxycinnamate',
    'enzacamene': '4_methylbenzylidene_camphor', 'meradimate': 'menthyl_anthranilate',
    'tinosorb_s': 'bis_ethylhexyloxyphenol_methoxyphenyl_triazine',
    'tinosorb_m': 'methylene_bis_benzotriazolyl_tetramethylbutylphenol',
    'uvinul_a_plus': 'diethylamino_hydroxybenzoyl_hexyl_benzoate',
    'uvinul_t_150': 'ethylhexyl_triazone', 'uvasorb_heb': 'diethylhexyl_butamido_triazone',
    'mexoryl_sx': 'terephthalylidene_dicamphor_sulfonic_acid',
    'mexoryl_xl': 'drometrizole_trisiloxane',
    'mexoryl_400': 'methoxypropylamino_cyclohexenylidene_ethoxyethylcyanoacetate',
    'sodium_dodecyl_sulphate': 'sodium_lauryl_sulfate', 'sodium_dodecyl_sulfate': 'sodium_lauryl_sulfate',
    'sodium_lauryl_sulphate': 'sodium_lauryl_sulfate', 'sodium_laureth_sulphate': 'sodium_laureth_sulfate',
    'methylene_chloride': 'dichloromethane', 'ethylene_glycol': 'glycol',
    'butylated_hydroxyanisole': 'bha', 'butylated_hydroxytoluene': 'bht',
    'monoethanolamine': 'ethanolamine', 'pdms': 'dimethicone', 'lilial': 'butylphenyl_methylpropional',
    '1_3_benzenediol': 'resorcinol', 'benzene_1_4_diol': 'hydroquinone',
    'carmine': 'ci_75470', 'tio2': 'titanium_dioxide', 'zno': 'zinc_oxide',
    'bp': 'benzophenone_3', 'tea': 'triethanolamine', 'dea': 'diethanolamine',
    'mea': 'ethanolamine', 'd4': 'cyclotetrasiloxane', 'd5': 'cyclopentasiloxane',
    'd6': 'cyclohexasiloxane', 'mit': 'methylisothiazolinone', 'cmit': 'methylchloroisothiazolinone',
    'pg': 'propylene_glycol', 'bg': 'butylene_glycol', 'ppd': 'p_phenylenediamine',
    'dep': 'diethyl_phthalate', 'dbp': 'dibutyl_phthalate', 'bac': 'benzalkonium_chloride',
    'bkc': 'benzalkonium_chloride', 'omc': 'ethylhexyl_methoxycinnamate', 'eph': 'phenoxyethanol',
    'aha': ['glycolic_acid', 'lactic_acid', 'mandelic_acid', 'malic_acid', 'tartaric_acid'],
    'pha': ['gluconolactone', 'lactobionic_acid'],
    'iron_oxides': ['ci_77491', 'ci_77492', 'ci_77499'],
    'sulfates': ['sodium_lauryl_sulfate', 'sodium_laureth_sulfate', 'ammonium_lauryl_sulfate',
                 'ammonium_laureth_sulfate', 'sodium_coco_sulfate'],
    'phthalates': ['dibutyl_phthalate', 'diethyl_phthalate', 'diethylhexyl_phthalate'],
    'peg': ['peg_8', 'peg_40', 'peg_100'],
    'paraben': ['methylparaben', 'ethylparaben', 'propylparaben', 'butylparaben',
                'isopropylparaben', 'isobutylparaben', 'benzylparaben', 'phenylparaben'],
    'rosehip_oil': ['rosa_canina_fruit_oil', 'rosa_rubiginosa_seed_oil'],
    'lavender_oil': ['lavandula_angustifolia_oil', 'lavandula_hybrida_oil', 'lavandula_intermedia_oil'],
    'aloe_vera': ['aloe_barbadensis_leaf_juice', 'aloe_barbadensis_leaf_extract', 'aloe_barbadensis_leaf_water'],
    'witch_hazel': ['hamamelis_virginiana_water', 'hamamelis_virginiana_leaf_extract'],
    'cica': ['centella_asiatica_extract', 'centella_asiatica_leaf_extract', 'madecassoside', 'asiaticoside'],
    'ceramides': ['ceramide_ap', 'ceramide_eop', 'ceramide_eos', 'ceramide_ng', 'ceramide_np', 'ceramide_ns'],
    'vitamin_a': ['retinol', 'retinal', 'retinyl_acetate', 'retinyl_palmitate'],
    'vitamin_c': ['ascorbic_acid', '3_o_ethyl_ascorbic_acid', 'ascorbyl_glucoside', 'ascorbyl_palmitate',
                  'magnesium_ascorbyl_phosphate', 'sodium_ascorbyl_phosphate', 'tetrahexyldecyl_ascorbate'],
    'vitamin_e': ['tocopherol', 'tocopheryl_acetate'],
}
# Pick the most informative 2006 role for the simplified category. Generic technical roles come last.
PREFERRED_ROLES = (
    'uv_filter', 'preservative', 'surfactant', 'humectant', 'emollient', 'moisturising', 'antioxidant',
    'soothing', 'skin_protecting', 'keratolytic', 'oxidising', 'reducing', 'emulsifying', 'solvent',
    'absorbent', 'cleansing', 'skin_conditioning', 'smoothing', 'buffering', 'chelating',
    'viscosity_controlling', 'emulsion_stabilising', 'film_forming', 'binding', 'cosmetic_colorant',
    'opacifying',
)
GENERIC_ROLES = {
    'antistatic', 'hair_conditioning', 'bulking', 'masking', 'denaturant', 'deodorant', 'antifoaming',
    'refatting', 'tonic', 'perfuming', 'plasticiser', 'anticaking', 'oral_care', 'hair_fixing', 'hair_dyeing',
}
# Project-curated simplified categories for modern ingredients and misleading legacy roles.
# UV filters are limited to names cited in Annex VI; inventory_functions keep the 2006 roles.
CURATED_CATEGORIES = {
    'uv_filter': '''
4-Methylbenzylidene Camphor|Benzophenone-3|Benzophenone-4|Benzophenone-5
Bis-Ethylhexyloxyphenol Methoxyphenyl Triazine|Butyl Methoxydibenzoylmethane
Diethylamino Hydroxybenzoyl Hexyl Benzoate|Diethylhexyl Butamido Triazone
Disodium Phenyl Dibenzimidazole Tetrasulfonate|Drometrizole Trisiloxane|Ethylhexyl Dimethyl PABA
Ethylhexyl Methoxycinnamate|Ethylhexyl Salicylate|Ethylhexyl Triazone|Homosalate|Isoamyl p-Methoxycinnamate
Methoxypropylamino Cyclohexenylidene Ethoxyethylcyanoacetate|Methylene Bis-Benzotriazolyl Tetramethylbutylphenol
Octocrylene|Phenylbenzimidazole Sulfonic Acid|Polysilicone-15|Terephthalylidene Dicamphor Sulfonic Acid
Titanium Dioxide|Tris-Biphenyl Triazine|Zinc Oxide
''',
    'exfoliant': '''
Betaine Salicylate|Capryloyl Salicylic Acid|Gluconolactone|Glycolic Acid|Lactic Acid|Lactobionic Acid
Mandelic Acid|Pyruvic Acid|Salicylic Acid
''',
    'retinoid': '''
Hydroxypinacolone Retinoate|Retinal|Retinol|Retinyl Acetate|Retinyl Linoleate|Retinyl Palmitate
Retinyl Propionate|Retinyl Retinoate
''',
    'barrier_lipid': '''
Ceramide 1|Ceramide 3|Ceramide 6 II|Ceramide AP|Ceramide AS|Ceramide EOP|Ceramide EOS|Ceramide NG
Ceramide NP|Ceramide NS|Hydroxypalmitoyl Sphinganine|Hydroxypropyl Bispalmitamide MEA|Phytosphingosine
Sphingolipids
''',
    'skin_brightening': '''
4-Butylresorcinol|Alpha-Arbutin|Arbutin|Glabridin|Hexylresorcinol|Isobutylamido Thiazolyl Resorcinol
Kojic Acid|Kojic Dipalmitate|Phenylethyl Resorcinol|Tranexamic Acid|Undecylenoyl Phenylalanine
''',
    'antioxidant': '''
3-O-Ethyl Ascorbic Acid|Ascorbyl Glucoside|Ascorbyl Tetraisopalmitate|Astaxanthin|Bakuchiol|Carnosine
Epigallocatechin Gallate|Ergothioneine|Hydroxyacetophenone|Lycopene|Malachite Extract
Pentaerythrityl Tetra-di-t-butyl Hydroxyhydrocinnamate|Phloretin|Resveratrol
Rosmarinus Officinalis Leaf Extract|Sodium Ascorbyl Phosphate|Thioctic Acid|Tocotrienols
''',
    'peptide': '''
Acetyl Hexapeptide-8|Acetyl Octapeptide-3|Acetyl Tetrapeptide-15|Copper Tripeptide-1
Dipeptide Diaminobutyroyl Benzylamide Diacetate|Hexapeptide-9|Oligopeptide-1|Palmitoyl Hexapeptide-12
Palmitoyl Pentapeptide-4|Palmitoyl Tetrapeptide-7|Palmitoyl Tripeptide-1|Palmitoyl Tripeptide-38
Palmitoyl Tripeptide-5|sh-Oligopeptide-1|Tetrapeptide-21|Tripeptide-1
''',
    'humectant': '''
Anhydroxylitol|Betaine|Fructooligosaccharides|Glyceryl Acrylate/Acrylic Acid Copolymer|Honey Extract
Hydrolyzed Hyaluronic Acid|Hydrolyzed Sodium Hyaluronate
Hydroxyethyl Urea|Hydroxypropyltrimonium Hyaluronate|Pantolactone|Polyglutamic Acid|Polyglycerin-6
Polyquaternium-51|Sodium Acetylated Hyaluronate|Tremella Fuciformis Sporocarp Extract|Xylitylglucoside
''',
    'skin_conditioning': '''
Alanine|Arginine|Asiaticoside|Asparagine|Aspartic Acid|Azelaic Acid|Beta-Glucan|Biosaccharide Gum-4
Creatine|Ectoin|Madecassic Acid|Madecassoside|Phenylalanine|Potassium Azeloyl Diglycinate|Propolis Extract
Snail Secretion Filtrate|Sodium Guaiazulene Sulfonate|Tryptophan
''',
    'solvent': '1,2-Hexanediol|Alcohol Denat.|Pentylene Glycol|Propanediol|SD Alcohol 40-B',
    'emulsifying': '''
Arachidyl Glucoside|C12-20 Alkyl Glucoside|C14-22 Alcohols|C20-22 Alcohols|C20-22 Alkyl Phosphate
Cetearyl Olivate|Cetyl PEG/PPG-10/1 Dimethicone|Lauryl PEG-10 Tris(Trimethylsiloxy)silylethyl Dimethicone
Lauryl PEG-9 Polydimethylsiloxyethyl Dimethicone|PEG-10 Dimethicone|PEG-12 Dimethicone
PEG-20 Glyceryl Triisostearate|PEG-7 Trimethylolpropane Coconut Ether|PEG-9 Polydimethylsiloxyethyl Dimethicone
PEG/PPG-18/18 Dimethicone|Polyglyceryl-10 Caprylate/Caprate|Polyglyceryl-6 Caprylate
''',
    'surfactant': '''
Lauryl Glucoside|Potassium Cocoyl Glycinate|Potassium Olivoyl Hydrolyzed Oat Protein
Sodium Babassuamphoacetate|Sodium Cocoyl Alaninate|Sodium Cocoyl Apple Amino Acids|Sodium Cocoyl Glycinate
Sodium Lauroyl Methyl Isethionate|Sodium Olivoyl Glutamate
''',
    'viscosity_controlling': '''
Acacia Senegal Gum|Acrylates/Beheneth-25 Methacrylate Copolymer|Acrylates/Palmeth-25 Acrylate Copolymer
Ammonium Acryloyldimethyltaurate/VP Copolymer|Ammonium Polyacryloyldimethyl Taurate
C30-45 Alkyl Cetearyl Dimethicone Crosspolymer|Caesalpinia Spinosa Gum|Cyamopsis Tetragonoloba Gum
Dehydroxanthan Gum|Dimethicone Crosspolymer|Dimethicone/Bis-Isobutyl PPG-20 Crosspolymer
Dimethicone/PEG-10/15 Crosspolymer|Hydroxyethyl Acrylate/Sodium Acryloyldimethyl Taurate Copolymer
Microcrystalline Wax|Polyacrylate Crosspolymer-6|Polyacrylate-13
Sodium Acrylate/Sodium Acryloyldimethyl Taurate Copolymer|Sodium Polyacryloyldimethyl Taurate
Tamarindus Indica Seed Gum
''',
    'film_forming': 'Poly C10-30 Alkyl Acrylate|Pullulan|VP/Eicosene Copolymer|VP/Hexadecene Copolymer|VP/VA Copolymer',
    'absorbent': '''
Avena Sativa Kernel Flour|Calcium Aluminum Borosilicate|Calcium Sodium Borosilicate|Charcoal Powder|Perlite
Tapioca Starch|Vinyl Dimethicone/Methicone Silsesquioxane Crosspolymer
''',
    'chelating': 'Caprylhydroxamic Acid|Tetrasodium Glutamate Diacetate|Trisodium Ethylenediamine Disuccinate',
    'antimicrobial': 'Silver Citrate|Sodium Anisate',
    'binding': 'Triethoxycaprylylsilane',
    'emollient': '''
Adansonia Digitata Seed Oil|Argania Spinosa Kernel Oil|Astrocaryum Murumuru Seed Butter|Beeswax
Bertholletia Excelsa Seed Oil|Bis-PEG-18 Methyl Ether Dimethyl Silane|Brassica Campestris Seed Oil
C13-14 Alkane|C13-15 Alkane|C15-19 Alkane|Calophyllum Inophyllum Seed Oil|Camellia Japonica Seed Oil
Camellia Oleifera Seed Oil|Cannabis Sativa Seed Oil|Caprylyl Caprylate/Caprate|Caprylyl Methicone
Carthamus Tinctorius Seed Oil|Coco-Caprylate|Copernicia Cerifera Cera|Corylus Avellana Seed Oil
Crambe Abyssinica Seed Oil|Dicaprylyl Carbonate|Diphenylsiloxy Phenyl Trimethicone|Disiloxane|Dodecane
Euphorbia Cerifera Cera|Garcinia Indica Seed Butter|Glyceryl Undecylenate|Glycine Max Oil
Gossypium Herbaceum Seed Oil|Helianthus Annuus Seed Cera|Heptyl Undecylenate|Hippophae Rhamnoides Fruit Oil
Hydrogenated Poly(C6-14 Olefin)|Hydrogenated Shea Butter|Hydrogenated Sweet Almond Oil|Juglans Regia Seed Oil
Linum Usitatissimum Seed Oil|Macadamia Integrifolia Seed Oil|Mangifera Indica Seed Butter|Methyl Trimethicone
Moringa Oleifera Seed Oil|Neopentyl Glycol Diheptanoate|Nigella Sativa Seed Oil|Olea Europaea Fruit Oil
Orbignya Oleifera Seed Oil|Oryza Sativa Bran Cera|Passiflora Edulis Seed Oil|Phytosterols
Phytosteryl/Octyldodecyl Lauroyl Glutamate|Plukenetia Volubilis Seed Oil|Propylheptyl Caprylate
Punica Granatum Seed Oil|Ribes Nigrum Seed Oil|Ricinus Communis Seed Oil|Rosa Rubiginosa Seed Oil
Rubus Idaeus Seed Oil|Sclerocarya Birrea Seed Oil|Sesamum Indicum Seed Oil|Shea Butter Ethyl Esters
Shorea Stenoptera Seed Butter|Simmondsia Chinensis Seed Oil|Simmondsia Chinensis Seed Wax
Theobroma Cacao Seed Butter|Theobroma Grandiflorum Seed Butter|Tridecane|Trisiloxane|Undecane|Vinyl Dimethicone
''',
    'essential_oil': '''
Abies Sibirica Oil|Anthemis Nobilis Flower Oil|Boswellia Carterii Oil|Cedrus Atlantica Bark Oil
Cedrus Atlantica Wood Oil|Chamomilla Recutita Flower Oil|Citrus Aurantifolia Oil|Citrus Grandis Peel Oil
Citrus Nobilis Peel Oil|Citrus Paradisi Peel Oil|Citrus Reticulata Peel Oil|Coriandrum Sativum Fruit Oil
Cupressus Sempervirens Oil|Elettaria Cardamomum Seed Oil|Foeniculum Vulgare Oil|Litsea Cubeba Fruit Oil
Melaleuca Alternifolia Leaf Oil|Mentha Arvensis Leaf Oil|Origanum Vulgare Oil|Pelargonium Graveolens Oil
Pinus Sylvestris Leaf Oil|Piper Nigrum Fruit Oil|Rosmarinus Officinalis Leaf Oil|Salvia Officinalis Oil
Salvia Sclarea Oil|Thymus Vulgaris Oil|Vetiveria Zizanoides Root Oil|Zingiber Officinale Root Oil
''',
    'botanical_extract': '''
Acer Saccharum Extract|Ahnfeltiopsis Concinna Extract|Aloe Barbadensis Leaf Extract|Aloe Barbadensis Leaf Juice
Aloe Barbadensis Leaf Juice Powder|Aloe Barbadensis Leaf Water|Althaea Officinalis Root Extract
Angelica Acutiloba Root Extract|Artemisia Princeps Leaf Extract|Bellis Perennis Flower Extract
Bupleurum Falcatum Root Extract|Calendula Officinalis Flower Extract|Camellia Oleifera Leaf Extract
Camellia Sinensis Leaf Extract|Camellia Sinensis Leaf Water|Centaurea Cyanus Flower Water
Centella Asiatica Leaf Extract|Centella Asiatica Root Extract|Chamomilla Recutita Flower Extract
Chrysanthemum Parthenium Flower/Leaf/Stem Juice|Citrus Aurantium Dulcis Fruit Extract|Citrus Limon Fruit Extract
Cocos Nucifera Fruit Extract|Coffea Arabica Seed Extract|Cucumis Sativus Fruit Extract|Curcuma Longa Root Extract
Epilobium Angustifolium Flower/Leaf/Stem Extract|Ginkgo Biloba Leaf Extract|Glycyrrhiza Glabra Root Extract
Hamamelis Virginiana Leaf Extract|Hibiscus Sabdariffa Flower Extract|Laminaria Ochroleuca Extract
Melia Azadirachta Flower Extract|Nelumbo Nucifera Flower Extract|Nymphaea Alba Flower Extract
Ophiopogon Japonicus Root Extract|Opuntia Ficus-Indica Stem Extract|Oryza Sativa Germ Extract
Paeonia Suffruticosa Root Extract|Panax Ginseng Root Extract|Panax Ginseng Root Water
Perilla Ocymoides Seed Extract|Polygonum Cuspidatum Root Extract|Portulaca Oleracea Extract
Punica Granatum Fruit Extract|Rosa Damascena Flower Water|Scutellaria Baicalensis Root Extract
Silybum Marianum Seed Extract|Tasmannia Lanceolata Fruit/Leaf Extract|Vaccinium Myrtillus Fruit Extract
Vitis Vinifera Fruit Water|Zingiber Officinale Root Extract
''',
    'ferment': '''
Bacillus/Soybean Ferment Extract|Bifida Ferment Filtrate|Bifida Ferment Lysate|Galactomyces Ferment Filtrate
Lactobacillus Ferment Lysate|Lactobacillus/Pumpkin Ferment Extract|Lactobacillus/Rice Ferment
Monascus/Rice Ferment|Pseudoalteromonas Ferment Extract|Saccharomyces Ferment Filtrate
Saccharomyces/Rice Ferment Filtrate
''',
    'fragrance': 'Parfum',
}
# Same material under another glossary name, or the colour index name of the same substance.
# Basis: 32006D0257 descriptions (for example 'Titanium dioxide (CI 77891)'). Levels never transfer.
RELATED_RECORDS = (
    ('Beeswax', 'Cera Alba', 'alternate_name'),
    ('Cera Microcristallina', 'Microcrystalline Wax', 'alternate_name'),
    ('Ceramide 1', 'Ceramide EOP', 'alternate_name'),
    ('Ceramide 3', 'Ceramide NP', 'alternate_name'),
    ('Ceramide 6 II', 'Ceramide AP', 'alternate_name'),
    ('Titanium Dioxide', 'CI 77891', 'colorant_name'),
    ('Zinc Oxide', 'CI 77947', 'colorant_name'),
)


def names_in(block):
    return [name for name in block.strip().replace('\n', '|').split('|') if name]


def edition_tree(directory, identifier):
    source = (directory / (identifier + '.xhtml')).read_bytes()
    if hashlib.sha256(source).hexdigest() != DIGESTS[identifier]:
        raise ValueError(f'Unexpected edition: {identifier}')
    return ET.fromstring(source)


def rows(directory, identifier):
    for row in edition_tree(directory, identifier).findall('.//{*}tr'):
        yield [' '.join(''.join(cell.itertext()).split()) for cell in row.findall('{*}td')]


def fragrance_entries(directory):
    """Extract all grouped INCI names from entries 327 to 371 of Regulation 2023/1545."""
    current = None
    for row in edition_tree(directory, '32023R1545').findall('.//{*}tr'):
        tds = row.findall('{*}td')
        cells = [' '.join(''.join(cell.itertext()).split()) for cell in tds]
        if not cells:
            continue
        first = cells[0].lstrip('‘')
        if len(cells) >= 7 and first.isdigit() and 327 <= int(first) <= 371:
            current = int(first)
            cell = tds[2]
        elif current is not None and 3 <= len(cells) <= 4:
            # Continuation rows inherit the entry number via HTML rowspan.
            cell = tds[1] if len(cells) == 4 else tds[0]
        else:
            if len(cells) >= 7 and first.isdigit():
                current = None
            continue
        paragraphs = cell.findall('.//{*}p')
        blocks = ([' '.join(''.join(p.itertext()).split()) for p in paragraphs]
                  if paragraphs else [' '.join(''.join(cell.itertext()).split())])
        for block in blocks:
            for name in (part.strip() for part in block.split(';') if part.strip()):
                yield current, name


def key(name):
    return re.sub('[^a-z0-9]+', '_', name.lower()).strip('_')


def record(name, category, source, locator, functions=()):
    return {'inci_name': name, 'category': category, 'inventory_functions': list(functions),
            'source_url': EU + source, 'source_entry': locator,
            'license': 'EU legal documents (see DATA.md)', 'screening_level': None,
            'concerns': [], 'related': []}


def primary_role(roles):
    return next((role for role in PREFERRED_ROLES if role in roles),
                next((role for role in roles if role not in GENERIC_ROLES), roles[0] if roles else ''))


def ingredients(directory):
    glossary = {}
    for r in rows(directory, '32025D1175'):
        if len(r) == 2 and r[0].isdigit():
            glossary.setdefault(r[1].upper(), int(r[0]))
    inventory = {r[0]: r for r in rows(directory, '32006D0257') if len(r) == 8}
    records = {}
    aliases = dict(SHORTCUTS)
    # Do not import the full synonym column: some historical entries conflict.
    for name in ('AQUA', 'GLYCERIN', 'NIACINAMIDE', 'DIMETHICONE', 'DISODIUM EDTA',
                 'GLYCYRRHETINIC ACID', 'PARAFFINUM LIQUIDUM', 'OCTOCRYLENE',
                 'TRIETHANOLAMINE', 'BUTYL METHOXYDIBENZOYLMETHANE'):
        aliases[key(inventory[name][1])] = key(name)

    def roles_for(name):
        row = inventory.get(name.upper())
        return list(dict.fromkeys(key(f) for f in row[-1].split('/') if key(f))) if row else []

    def add(name, category=None):
        index = glossary[name.upper()]
        if key(name) in records:
            if records[key(name)]['source_entry'] != index:
                raise ValueError(f'Conflicting names: {name}')
            return
        roles = roles_for(name)
        function = primary_role(roles)
        entry = record(name, category or function or 'unclassified', '32025D1175', index, roles)
        if not category and function:
            entry['category_source'] = '32006D0257: ' + name.upper()
        records[key(name)] = entry

    for name in names_in(NAMES):
        add(name)
    for name, section in [('Benzene', 'II/47'), ('Mercury and its compounds', 'II/221'),
                          ('Dichloromethane', 'III/7')]:
        records[key(name)] = record(name, 'unclassified', COSMETICS, section, roles_for(name))
    aliases['mercury_compounds'] = 'mercury_and_its_compounds'
    aliases['mercury'] = 'mercury_and_its_compounds'
    for stem in ('methyl', 'ethyl', 'butyl', 'propyl'):
        aliases[stem + '_paraben'] = stem + 'paraben'
        aliases[stem + '_4_hydroxybenzoate'] = stem + 'paraben'
    for alias in ('mci_mi', 'kathon_cg', 'methylchloroisothiazolinone_methylisothiazolinone',
                  'methylisothiazolinone_methylchloroisothiazolinone'):
        aliases[alias] = ['methylchloroisothiazolinone', 'methylisothiazolinone']
    aliases['parabens'] = aliases['paraben']
    # The original act lists the older names; the amendment lists additional ones.
    legacy = {}
    for row in rows(directory, COSMETICS):
        if len(row) >= 8 and row[0].isdigit() and 67 <= int(row[0]) <= 92:
            legacy.setdefault(int(row[0]), row[2])
    for number, name in legacy.items():
        if number in (79, 83):  # Withdrawn; 83 is handled under the later act below.
            continue
        add(name.title(), 'fragrance')
        annotate(records, key(name), 3, COSMETICS, f'III/{number}', 'fragrance allergen')
    for number, name in fragrance_entries(directory):
        display = re.sub(r' oil$', ' Oil', name)
        if display == 'Tetramethyl acetyloctahydronaphthalenes':
            display = 'Tetramethyl Acetyloctahydronaphthalenes'
        add(display, 'fragrance')
        annotate(records, key(display), 3, '32023R1545', f'III/{number}', 'fragrance allergen')
    return records, aliases


def annotate(records, name, level, source, locator, reason):
    entry = records[name]
    if entry['screening_level'] is not None:
        raise ValueError(f'Duplicate flag: {name}')
    entry['screening_level'] = level
    entry['screening_reference'] = f'{source} {locator}'
    if reason not in entry['concerns']:
        entry['concerns'].append(reason)


def apply_flags(records):
    # Editorial review priorities, not toxicity scores. Every row points to one dated text.
    def mark(level, source, annex, entries, reason):
        for name, number in entries.items():
            annotate(records, name, level, source, f'{annex}/{number}', reason)

    use = 'Check the intended use and concentration for this function.'
    mark(1, COSMETICS, 'V', {
        'sodium_benzoate': 1, 'benzoic_acid': 1, 'potassium_sorbate': 4, 'sorbic_acid': 4,
        'dehydroacetic_acid': 13, 'sodium_dehydroacetate': 13, 'imidazolidinyl_urea': 27,
        'phenoxyethanol': 29, 'dmdm_hydantoin': 33, 'diazolidinyl_urea': 46, 'chlorphenesin': 50,
        'benzethonium_chloride': 53, 'benzalkonium_chloride': 54,
    }, use)
    mark(1, COSMETICS, 'VI', {
        'phenylbenzimidazole_sulfonic_acid': 6, 'butyl_methoxydibenzoylmethane': 8,
        'ethylhexyl_methoxycinnamate': 12, 'ethylhexyl_triazone': 15, 'ethylhexyl_salicylate': 20,
        'bis_ethylhexyloxyphenol_methoxyphenyl_triazine': 25, 'diethylamino_hydroxybenzoyl_hexyl_benzoate': 28,
    }, use)
    mark(1, '32014R1004', 'V', {'methylparaben': 12, 'ethylparaben': 12}, use)
    mark(2, '32014R1004', 'V', {'butylparaben': '12a', 'propylparaben': '12a'},
         'Check age, application site and leave-on use for young children.')
    mark(2, '32024R0996', 'III', {'kojic_acid': 375, 'alpha_arbutin': 377, 'arbutin': 378},
         'Check product type and concentration for skin-lightening use.')
    mark(2, '32024R0996', 'V', {'triclocarban': 23, 'triclosan': 25},
         'Check product type, including age guidance for toothpaste.')
    mark(2, '32022R1176', 'VI', {'benzophenone_3': 4, 'octocrylene': 10},
         'Check UV filter concentration and spray format.')
    mark(2, '32022R2195', 'VI', {'homosalate': 3}, 'Check application site and product format.')
    mark(2, '32022R2195', 'III', {'bht': 325}, 'Check product type and concentration.')
    mark(2, '32021R0850', 'III', {'salicylic_acid': 98}, 'Check use, product type and age guidance.')
    mark(2, COSMETICS, 'III', {'ammonia': 4, 'hydrogen_peroxide': 12, 'hydroquinone': 14,
         'sodium_hydroxide': '15a', 'potassium_hydroxide': '15a', 'resorcinol': 22,
         'talc': 59, 'benzoyl_peroxide': 94}, 'Check product-specific conditions and pack warnings.')
    mark(2, COSMETICS, 'Article 19(1)', {'parfum': 'g'}, 'The composition of this mixture is not specified.')
    mark(3, '32024R0996', 'III', {'retinol': 376, 'retinyl_acetate': 376, 'retinyl_palmitate': 376},
         'Check the vitamin A warning and other sources of exposure.')
    mark(3, COSMETICS, 'III', {'p_phenylenediamine': 8}, 'Check the hair dye allergy warning.')
    mark(3, '32017R1224', 'V', {'methylisothiazolinone': 57}, 'Check rinse-off use and sensitization history.')
    mark(3, '32014R1003', 'V', {'methylchloroisothiazolinone': 39},
         'Check for the MCI/MI mixture; the citation concerns that combination.')
    special = 'Verify exact identity, exceptions and current local rules before interpreting this match.'
    mark(4, COSMETICS, 'II', {'benzene': 47, 'mercury_and_its_compounds': 221, 'lead_acetate': 289,
         'coal_tar': 420, 'dibutyl_phthalate': 675, 'diethylhexyl_phthalate': 677}, special)
    mark(4, '32014R0358', 'II', {'isopropylparaben': 1374, 'isobutylparaben': 1375,
         'phenylparaben': 1376, 'benzylparaben': 1377}, special)
    mark(4, '32019R0831', 'II', {'quaternium_15': 1386, 'cyclotetrasiloxane': 1388,
         'dichloromethane': 1389, 'formaldehyde': 1577}, special)
    mark(4, '32021R1902', 'II', {'butylphenyl_methylpropional': 1666, 'zinc_pyrithione': 1670}, special)
    mark(4, '32024R0996', 'II', {'4_methylbenzylidene_camphor': 1730}, special)

    # Only names listed in an entry's ingredient-name column are flagged, never other group members.
    mark(1, COSMETICS, 'V', {
        'sodium_sulfite': 9, 'sodium_bisulfite': 9, 'sodium_metabisulfite': 9, 'hexetidine': 19,
        'piroctone_olamine': 35, 'o_cymen_5_ol': 38, 'chlorhexidine_digluconate': 42,
    }, use)
    mark(1, COSMETICS, 'VI', {
        'terephthalylidene_dicamphor_sulfonic_acid': 7, 'isoamyl_p_methoxycinnamate': 14,
        'drometrizole_trisiloxane': 16, 'diethylhexyl_butamido_triazone': 17, 'ethylhexyl_dimethyl_paba': 21,
        'benzophenone_4': 22, 'benzophenone_5': 22, 'disodium_phenyl_dibenzimidazole_tetrasulfonate': 24,
        'polysilicone_15': 26,
    }, use)
    mark(1, '32018R0885', 'VI', {'methylene_bis_benzotriazolyl_tetramethylbutylphenol': 23}, use)
    mark(1, '32014R0866', 'V', {'cetrimonium_bromide': 44}, use)
    mark(2, '32014R0866', 'III', {'cetrimonium_chloride': 265, 'behentrimonium_chloride': 266},
         'Check product type and concentration for non-preservative use.')
    mark(2, '32014R0866', 'VI', {'tris_biphenyl_triazine': 29}, 'Check UV filter concentration and spray format.')
    mark(2, COSMETICS, 'V', {'iodopropynyl_butylcarbamate': 56}, 'Check product type, concentration and age guidance.')
    mark(2, COSMETICS, 'III', {'etidronic_acid': 53}, 'Check product type and concentration.')
    mark(2, '32019R0698', 'V', {'climbazole': 32}, 'Check product type and concentration.')
    inhalation = 'Check concentration and avoid applications that may lead to inhalation exposure.'
    mark(2, '32019R0831', 'V', {'polyaminopropyl_biguanide': 28}, inhalation)
    mark(2, '32016R0621', 'VI', {'zinc_oxide': 30}, inhalation)
    mark(2, '32020R1684', 'VI', {'methoxypropylamino_cyclohexenylidene_ethoxyethylcyanoacetate': 32},
         'Check concentration, inhalation exposure and nitrosamine conditions.')
    powder = 'Check product format; powder forms must meet the inhalation conditions in Annex III No 321.'
    mark(2, '32021R0850', 'VI', {'titanium_dioxide': 27}, powder)
    mark(2, '32021R0850', 'IV', {'ci_77891': 143}, powder)
    mark(2, '32021R1902', 'III', {'zinc_gluconate': 24}, 'Check the concentration limit for water-soluble zinc salts.')
    mark(2, '32021R1902', 'V', {'sodium_hydroxymethylglycinate': 51},
         'Check concentration and the releasable formaldehyde condition.')


def apply_curation(records):
    curated = set()
    for category, block in CURATED_CATEGORIES.items():
        for name in names_in(block):
            entry = records.get(key(name))
            if entry is None or key(name) in curated:
                raise ValueError(f'Unknown or repeated curated name: {name}')
            if entry['category'] == 'fragrance' and category != 'fragrance':
                raise ValueError(f'Curated category would hide a fragrance allergen: {name}')
            curated.add(key(name))
            entry['category'] = category
            entry['category_source'] = 'project'
    for first, second, relation in RELATED_RECORDS:
        a, b = key(first), key(second)
        if a == b or a not in records or b not in records:
            raise ValueError(f'Invalid related pair: {first} / {second}')
        records[a]['related'].append({'key': b, 'relation': relation})
        records[b]['related'].append({'key': a, 'relation': relation})
    for entry in records.values():
        entry['related'].sort(key=lambda item: item['key'])


def build(directory):
    records, aliases = ingredients(directory)
    apply_curation(records)
    apply_flags(records)
    return {'version': '2.4.0', 'last_updated': '2026-12-31', 'total_ingredients': len(records),
            'ingredients': dict(sorted(records.items())), 'synonyms': dict(sorted(aliases.items())),
            'provenance': 'DATA.md'}


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Provide the directory of verified XHTML editions listed in DATA.md.')
    print(json.dumps(build(Path(sys.argv[1])), indent=2))
