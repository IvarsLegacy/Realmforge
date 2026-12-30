-- Skyrim 1.7 beta of Realmforge.dll: the same source against alandtse's CommonLibSSE-NG 22.x, which knows 1.7.x and its
-- Address Library. Used by tools\build17.ps1, which copies this file and src\ into a work folder.
--   COMMONLIB_PATH   checkout of https://github.com/alandtse/CommonLibSSE-NG
set_xmakever('3.0.1')
includes(os.getenv('COMMONLIB_PATH'))

set_project('Realmforge')
set_version('0.1.1')
set_license('GPL-3.0')
set_languages('c++23')
set_toolset('msvc', 'ninja')
add_rules('mode.release')

target('Realmforge')
    add_deps('commonlibsse-ng')
    add_rules('commonlibsse-ng.plugin', {
        name        = 'Realmforge',
        author      = 'LencevioX',
        description = 'Found your own realm, conquer territory and become High King.'
    })
    add_files('src/*.cpp')
    add_includedirs('src')
    set_pcxxheader('src/pch.h')
    add_cxxflags('/EHsc', '/utf-8', '/permissive-', '/Zc:preprocessor', '/wd4100', '/wd4189', {force = true})
    -- keep the build machine's folders out of the DLL (log and error texts)
    add_cxxflags('/d1trimfile:' .. os.getenv('COMMONLIB_PATH'):gsub('/', '\\') .. '\\', {force = true})
    add_defines('REALMFORGE_BUILD17')
