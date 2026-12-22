# Jak przygotować treści do demonstracji

## Praca redaktora

1. **Strona główna**. W `strona-glowna.tresc` ustaw kolejność kafelków, przypisz każdemu kategorię i wybierz ikonę. Powiązanie z kategorią jest konieczne. Tytuł może zastąpić nazwę kategorii.
2. **Podstrona**. Wybierz kategorię główną dla podstrony pierwszego poziomu. Głębiej położoną podstronę przypisz w relacji `podstrony` jej rodzica. Jeżeli nie chcesz duplikatu, nie przypisuj jej jednocześnie do kategorii głównej.
3. **Strona**. Ustaw nazwę, opis, miniaturę oraz docelową podstronę lub kategorię. Przy obu relacjach eksporter daje pierwszeństwo podstronie. Przeciągnij bloki w oczekiwanej kolejności.
4. **Tryb przewijany**. Ustaw `typPrezentacji = przewijana`. Wymieszaj kolorowe kafelki, obrazy, bloki tekstu i treść z CKEditora.
5. **Karty**. Ustaw `typPrezentacji = karty`. Każdy komponent `elementy.karta` zaczyna kolejną zakładkę. Dopisane po nim bloki należą do niej aż do następnej karty. Zacznij od karty, żeby uniknąć dodatkowej zakładki wstępnej.
6. **Cytaty**. Zachowaj slug kategorii `cytaty`. Przypisz do cytatu autora z kolekcji Postacie. Kolejność autorów określa `order`, a cytatów `indeks`. Losowanie obejmuje wszystkie niepuste cytaty i przy co najmniej dwóch rekordach zmienia indeks po każdym naciśnięciu.
7. **Publikacja**. Do podglądu wystarczy zapisać zmiany w Strapi. Do zwykłego wydania opublikuj również powiązane rekordy i stronę główną. Po publikacji zbuduj nową wersję z `HPS_USE_SNAPSHOT=OFF` i `HPS_PREVIEW_DRAFTS=OFF`. Zainstalowana kopia zachowuje treść z chwili jej budowania.

## Podgląd redakcyjny

Włącz `HPS_PREVIEW_DRAFTS` dla konfiguracji Debug zgodnie z [instrukcją budowania](../README.md). Podczas każdego budowania eksporter najpierw pobiera wydanie opublikowane, potem pobiera te same typy treści z parametrem [status=draft](https://docs.strapi.io/cms/api/rest/status). Parametr obejmuje też kolejne strony odpowiedzi i dodatkowe zapytania o zagnieżdżone podstrony. Kompilacja zatrzymuje się po błędzie odczytu. Nie ma automatycznego przełączenia na nieaktualną kopię.

W Strapi 5 opublikowany dokument może mieć także identyczną kopię roboczą z pustym `publishedAt`. Ponadto middleware `strony-populate.ts` z tego projektu nie zwraca dat w polach artykułu. Eksporter łączy rekordy po `documentId`, porównuje zwróconą zawartość i pomija techniczne identyfikatory oraz znaczniki czasu. Porównanie dotyczy pól widocznych w REST API. Zmiany pól ukrytych przez middleware nie są wykrywane.

| Etykieta | Znaczenie |
|---|---|
| Szkic | Istnieje wersja robocza bez odpowiednika w wydaniu publicznym. |
| Zmiany | Istnieją obie wersje i różnią się zawartością. Podgląd pokazuje nowszą wersję roboczą. |
| Zawiera szkice | Wewnątrz działu lub listy autora znajduje się szkic albo zmieniony wpis. |
| Brak etykiety | Wpis jest opublikowany i nie wykryto różnic. |

Podgląd dotyczy typów treści obsługiwanych przez aplikację. Zmiany menu widać w pasku strony głównej. Dla cytatów etykiety są osobne przy poszczególnych tekstach i przy losowaniu, a skrót „Szkice” otwiera listę autora. Liczba przy skrócie określa liczbę pozycji na liście, więc kilka zmienionych cytatów tej samej osoby daje jedną pozycję. Puste cytaty są pomijane. Artykuł bez rodzica znajdziesz na liście, jeśli jest nowy lub zmieniony. Brak pliku w niedokończonym bloku obrazu w takim artykule daje komunikat zastępczy.

### Dostęp do szkiców

Flaga steruje zawartością pakietu. Dostęp do szkiców przez REST API zależy od konfiguracji serwera. Podczas testu 22 grudnia 2026 serwer odpowiadał na żądania szkiców bez uwierzytelnienia. Jeżeli szkice mają pozostać poufne, ogranicz po stronie Strapi dostęp do wersji roboczych dla anonimowych żądań we wszystkich używanych typach treści. Zachowaj publiczny odczyt wydań opublikowanych.

Jeżeli serwer wymaga uwierzytelnienia do szkiców, ustaw w środowisku procesu budującego `HPS_STRAPI_TOKEN` z [tokenem Content API](https://docs.strapi.io/cms/features/api-tokens) ograniczonym do odczytu potrzebnych kolekcji, relacji i strony głównej. W Bash możesz podać go bez zapisywania wartości w historii poleceń.

```bash
read -rs -p 'Token podglądu Strapi ' HPS_STRAPI_TOKEN
printf '\n'
export HPS_STRAPI_TOKEN
cmake --build build-preview
unset HPS_STRAPI_TOKEN
```

Eksporter przesyła token wyłącznie w nagłówku zapytań o szkice do `https://hpsgrupa.pl/api/`. Token jest opcjonalny. Nie podawaj go jako argumentu CMake ani jako części adresu URL. Dołączone źródła i pliki zasobów go nie zawierają. Pliki z `/uploads/` i opublikowane wersje nadal muszą być dostępne bez tokenu. Opcja `--freeze` jest przeznaczona wyłącznie do wydań publicznych.

Wersja podglądowa zawiera kopię danych w plikach katalogu budowania i w pakiecie aplikacji. Zmiana uprawnień, usunięcie dokumentu z CMS lub unieważnienie tokenu nie usunie wcześniej pobranych kopii.

## Co zwróciło publiczne API

Stan eksportu z 21 grudnia 2026 obejmuje 9 kategorii, 1 podstronę, 5 rekordów stron, 2 autorów cytatów, 3 cytaty i 21 unikalnych obrazów. Dane z plikami zajmują 2 009 196 bajtów. Sześć pustych kategorii pozostaje na stronie głównej, aby redaktorzy mogli sprawdzić układ. „Harcerz” zawiera opis i miniaturę, lecz lista bloków jest pusta. „Ogólne” ma pustą treść i brak rodzica. Jest w katalogu, ale nie pojawia się w nawigacji.

| Zapytanie GET względem https://hpsgrupa.pl | Wykorzystanie |
|---|---|
| `/api/strona-glowna` | Kolejność i obrazy kafelków startowych |
| `/api/kategorie-glowne?populate[podstronas][populate][0]=podstrony` | Kategorie, ich podstrony i relacja z kolejnym poziomem |
| `/api/podstrony` | Miniatury oraz relacje z artykułami |
| `/api/strony` | Artykuły i Dynamic Zone |
| `/api/cytaty` | Cytaty z relacją do autora |
| `/api/postacie` | Nazwiska, zdjęcia i kolejność autorów cytatów |

Każda kolekcja jest pobierana do ostatniej strony według `meta.pagination`. Identyfikatorem rekordu jest `documentId`. Aktualne middleware dla `/api/podstrony` nadpisuje `populate`. Eksporter w razie potrzeby rozszerza więc zapytanie o kategorie o kolejne relacje. Przy głębokich drzewach serwer może ograniczyć zagnieżdżanie parametrów. Poniższa poprawka wystawia bezpośrednie dzieci każdej podstrony i pozwala obejść ten problem bez kolejnych zmian aplikacji.

Publiczne wywołania `/api/listy`, `/api/o-aplikacji` i `/api/boczne-menu` zwróciły HTTP 403. Eksporter ich nie wymaga. W tej wersji nie ma osobnych szablonów tych kolekcji. Nie ma potrzeby przyznawania dodatkowych uprawnień publicznych do działania obecnego demo.

## Opcjonalna poprawka kolejności

Oba typy rekordów nie mają wspólnego pola pozycji. Domyślna kolejność wewnątrz kategorii to podstrony w kolejności relacji, następnie artykuły w kolejności zwróconej przez Strapi. Dla artykułów przypisanych wprost do kategorii kolejność API może zmieniać się po publikacji.

[Poprawka strapi-order.patch](strapi-order.patch) dodaje opcjonalne pole całkowite `kolejnosc` do Strony i Podstrony, uzupełnia listę pól middleware i dodaje relację `podstrony` do odpowiedzi. Jest przygotowana dla przesłanych schematów. Sprawdzono na kopii ich plików, że łatkę można zastosować. Nie uruchamiano zmienionego backendu. Eksporter i APK działają również bez niej.

W osobnej gałęzi repozytorium CMS, z katalogu zawierającego `src/api`, sprawdź różnice i zastosuj łatkę, jeśli chcesz wprowadzić te pola. Zastąp ścieżkę w pierwszym poleceniu lokalną ścieżką projektu Qt.

```sh
patchfile=/sciezka/do/niezbednik/docs/strapi-order.patch
git apply --check "$patchfile"
git apply "$patchfile"
git diff -- src/api
npm run develop
```

Po ponownym uruchomieniu Strapi wpisz przykładowo 10 dla „Postaci”, 20 dla HZNP i 30 dla „Harcerza”. Mniejsze liczby pojawiają się wyżej. Pozycja 15 pozwala wstawić nowy artykuł między dwie istniejące pozycje. Puste pola trafiają na koniec, remisy zachowują kolejność wejściową. To jest jedno pole na rekord, więc będzie on miał tę samą pozycję we wszystkich miejscach użycia.

## Eksport i rozszerzanie

Aby zapisać osobną edycję i uruchomić ją później bez CMS, wykonaj z głównego katalogu projektu Qt

```sh
python3 -B tools/export.py --freeze out/edycja-2
cmake -S . -B build-2 -G Ninja -DHPS_USE_SNAPSHOT=ON \
    -DHPS_SNAPSHOT_DIR="$PWD/out/edycja-2"
cmake --build build-2
```

Katalog docelowy eksportu musi być nowy. Do testów z innym hostem służy `--url` lub opcja CMake `-DHPS_CMS_URL=https://example.org`. Obrazy w CKEditorze powinny wskazywać na bibliotekę `/uploads/` tego samego hosta. Po zmianie hosta popraw także stare bezwzględne adresy w treści.

- **Katalog**. `catalog.json` zawiera identyfikatory kafelków w `home`, słownik stron w `nodes` i sumy kontrolne obrazów w `files`. Węzły typu `folder` mają uporządkowaną tablicę `children`, węzły typu `article` mają `tabs[].blocks`. Węzeł `quotes` zawiera dodatkową listę do losowania.
- **Obrazy**. Każdy oryginał z `thumbnail`, Strapi Blocks lub `img src` trafia do paczki jednokrotnie dla danego URL. Warianty rozdzielczości z `srcset` są pomijane. Eksporter wydziela obrazy z HTML razem z podpisem. QML korzysta z lokalnego dostawcy obrazów, który obsługuje wyłącznie pliki w zasobach aplikacji.
- **Zakres formatowania**. CKEditor zachowuje akapity, podstawowe wyróżnienia, nagłówki, listy, cytaty i proste tabele. Style CSS oraz aktywne adresy odnośników są pominięte. W kafelkach obsługiwany jest prosty Markdown. Bloki menu i kafelki podstron wewnątrz artykułu są prezentowane statycznie. Wideo, audio, pliki PDF, zdalne osadzenia i grafiki z obcych hostów wymagają dodatkowych rendererów. Nieobsługiwane źródło obrazu lub nieznany komponent powodują błąd eksportu.
- **Nowy blok**. Dodaj mapowanie w `tools/blocks.py`, element testowy w `tests/test_export.py` i komponent w `qml/BlockView.qml`. Dla nowego pola multimedialnego upewnij się, że middleware zwraca URL, a konwerter wywołuje `media(...)`. Zmiany w już obsługiwanych artykułach wymagają tylko publikacji i kolejnej kompilacji.

## Krótki test dla autorów

W trybie samolotowym uruchom świeżo zainstalowaną aplikację, przeczytaj każdą kartę HZNP i sprawdź zdjęcia wraz z podpisami. Obróć telefon i wróć systemowym przyciskiem. Porównaj kolejność sekcji „Harcerskiej geoskrytki” z edytorem i sprawdź losowanie oraz obie listy autorskie. Przy zgłaszaniu problemu podaj tytuł, numer karty, orientację i wersję Androida. Dołącz zrzut ekranu oraz informację, jaki efekt był oczekiwany.
