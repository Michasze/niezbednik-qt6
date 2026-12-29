cmake_minimum_required(VERSION 3.22)
project(Niezbednik VERSION 0.2.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
# Awaryjny build z pobranego jsona
option(HPS_USE_SNAPSHOT "Use a local CMS edition without connecting to Strapi" OFF)
# Skompiluj z podglądem nieopublikowanych artykułów
option(HPS_PREVIEW_DRAFTS "Include unpublished Strapi content in Debug builds only" OFF)
option(HPS_TESTS "Build desktop acceptance tests for the supplied edition" OFF)
if(HPS_PREVIEW_DRAFTS)
  # Nie da się podejrzeć draftów na snapshocie
    if(HPS_USE_SNAPSHOT)
        message(FATAL_ERROR "Podgląd szkiców wymaga pobrania treści ze Strapi. Ustaw HPS_USE_SNAPSHOT=OFF.")
    endif()
    # Szkice tylko w trybie debug, kolejne zabezpieczenie przed przypadkową publikacją
    if(NOT CMAKE_CONFIGURATION_TYPES)
        if(NOT CMAKE_BUILD_TYPE)
            set(CMAKE_BUILD_TYPE Debug CACHE STRING "Build type" FORCE)
        elseif(NOT CMAKE_BUILD_TYPE MATCHES "^[Dd][Ee][Bb][Uu][Gg]$")
            message(FATAL_ERROR "HPS_PREVIEW_DRAFTS wymaga Debug. Do wydania ustaw HPS_PREVIEW_DRAFTS=OFF.")
        endif()
    endif()
    message(STATUS "Podgląd Strapi: pakiet Debug będzie zawierał nieopublikowane treści.")
endif()

find_package(Qt6 6.9 REQUIRED COMPONENTS Quick QuickControls2 Svg)
find_package(Python3 3.10 REQUIRED COMPONENTS Interpreter)
qt_standard_project_setup(REQUIRES 6.9)

# Adres backendu z treściami do apki
set(HPS_CMS_URL "https://hpsgrupa.pl" CACHE STRING "Strapi origin")
# Adres awaryjnego jsona
set(HPS_SNAPSHOT_DIR "${PROJECT_SOURCE_DIR}/snapshot" CACHE PATH "Frozen edition")
# Adres skryptu pythona do zrzucania assetów z CMSa
set(exporter "${PROJECT_SOURCE_DIR}/tools/export.py")
set(resources "${PROJECT_BINARY_DIR}/generated/$<CONFIG>/offline.cpp")
set(edition_args --url "${HPS_CMS_URL}")
if(HPS_USE_SNAPSHOT)
    set(edition_args --snapshot "${HPS_SNAPSHOT_DIR}")
elseif(HPS_PREVIEW_DRAFTS)
    list(APPEND edition_args "$<$<CONFIG:Debug>:--preview-drafts>")
endif()

# A real build refreshes the edition. A failed import must stop the build.
add_custom_target(edition
    COMMAND "${Python3_EXECUTABLE}" -B "${exporter}" ${edition_args}
            --rcc "$<TARGET_FILE:Qt6::rcc>" --cpp "${resources}"
    BYPRODUCTS "${resources}"
    COMMENT "Preparing the offline edition"
    COMMAND_EXPAND_LISTS
    VERBATIM)
set_source_files_properties("${resources}" PROPERTIES
    GENERATED TRUE SKIP_AUTOGEN TRUE COMPILE_OPTIONS "$<$<CXX_COMPILER_ID:GNU,Clang>:-g0>")
qt_add_executable(niezbednik src/main.cpp src/Pictures.cpp src/Pictures.h "${resources}")
add_dependencies(niezbednik edition)
if(HPS_PREVIEW_DRAFTS)
    target_compile_definitions(niezbednik PRIVATE "$<$<CONFIG:Debug>:HPS_PREVIEW_DRAFTS>")
endif()
target_link_libraries(niezbednik PRIVATE Qt6::Quick Qt6::QuickControls2 Qt6::Svg)
set(views Main Theme Home Folder Article BlockView Photo NavButton DraftBadge)
foreach(view IN LISTS views)
    set_source_files_properties(qml/${view}.qml PROPERTIES QT_RESOURCE_ALIAS ${view}.qml)
    list(APPEND qml_files qml/${view}.qml)
endforeach()
set_source_files_properties(qml/Theme.qml PROPERTIES QT_QML_SINGLETON_TYPE TRUE)
qt_add_qml_module(niezbednik URI HPS QML_FILES ${qml_files})

if(CMAKE_SYSTEM_NAME STREQUAL "Darwin")
    set(mac_name "Niezbędnik Harcerski")
    set(mac_id "pl.hpsgrupa.niezbednik")
    if(HPS_PREVIEW_DRAFTS)
        set(mac_name "Niezbędnik – szkice")
        string(APPEND mac_id ".preview")
    endif()
    set_target_properties(niezbednik PROPERTIES
        MACOSX_BUNDLE TRUE
        MACOSX_BUNDLE_GUI_IDENTIFIER "${mac_id}"
        MACOSX_BUNDLE_BUNDLE_NAME "${mac_name}"
        MACOSX_BUNDLE_BUNDLE_VERSION "${PROJECT_VERSION}"
        MACOSX_BUNDLE_SHORT_VERSION_STRING "${PROJECT_VERSION}")
endif()

if(ANDROID)
  #Wsparcie zewnętrznej biblioteki openssl
    include("${PROJECT_SOURCE_DIR}/third_party/android_openssl/android_openssl.cmake")
    add_android_openssl_libraries(niezbednik)
  #Nazwa apki zależna od buildu
    set(app_label "Niezbędnik Harcerski")
    set(app_package "pl.hpsgrupa.niezbednik")
    if(HPS_PREVIEW_DRAFTS)
        set(app_label "Niezbędnik – szkice")
        string(APPEND app_package ".preview")
    endif()
    set_target_properties(niezbednik PROPERTIES
        QT_ANDROID_PACKAGE_SOURCE_DIR "${PROJECT_SOURCE_DIR}/android"
        QT_ANDROID_APP_NAME "${app_label}"
        QT_ANDROID_PACKAGE_NAME "${app_package}"
        QT_ANDROID_LEGACY_PACKAGING TRUE
        QT_ANDROID_MIN_SDK_VERSION 29
        QT_ANDROID_TARGET_SDK_VERSION 36
        QT_ANDROID_VERSION_CODE 2
        QT_ANDROID_VERSION_NAME "${PROJECT_VERSION}")
endif()

if(HPS_TESTS AND NOT ANDROID)
    enable_testing()
    find_package(Qt6 REQUIRED COMPONENTS Test)
    target_link_libraries(niezbednik PRIVATE Qt6::Test)
    target_compile_definitions(niezbednik PRIVATE HPS_TESTS)
    target_sources(niezbednik PRIVATE tests/acceptance.cpp)
    add_test(NAME exporter COMMAND "${Python3_EXECUTABLE}" -B -m unittest discover
             -s "${PROJECT_SOURCE_DIR}/tests")
    add_test(NAME navigation COMMAND niezbednik --test-edition)
    set_tests_properties(navigation PROPERTIES TIMEOUT 50
        ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QT_QUICK_BACKEND=software")
endif()
