import argparse
import re
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(
        description="CLI-Утилита для работы с godot-cpp от WolfieByCamfire! Добро пожаловать в разработку игр на C++ в Godot Engine без боли и рутины! ^_^",
        prog="godot-cpp-cli",
    )
    
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Создать С++ шаблон для Godot проекта")
    init_parser.add_argument("project_name", metavar="project-name", type=str, help="Имя проекта")
    init_parser.add_argument("godot_version", metavar="godot-version", type=str, help="Твоя версия Godot (например 4.5 или 4.6)")
    init_parser.add_argument("--gdscript-friendly", action="store_true", help="Использовать гибридный подход при разработке (С++ <-> GDScript)?")

    build_parser = subparsers.add_parser("build", help="Пересобрать проект")
    build_parser.add_argument("--release", action="store_true", help="Сгенерировать Release сборку?")
    
    doctor_parser = subparsers.add_parser("doctor", help="Проверить наличие зависимостей")
    

    new_parser = subparsers.add_parser("new", help="Создать новый C++ скрипт")
    new_parser.add_argument('class_name', metavar='class-name', type=str, help="Имя класса")
    new_parser.add_argument("--extend", help="Наследование класса", type=str, nargs='?', default='Node')
    new_parser.add_argument("--tool", action="store_true", help="Зарегистрировать класс как Tool (выполняется в редакторе)?")
    args = parser.parse_args()

    if args.command == "new":
        base_header = to_snake_case(args.extend)
        include_path = f"#include <godot_cpp/classes/{base_header}.hpp>" if (Path("build/godot-cpp/gen/include/godot_cpp/classes") / f"{base_header}.hpp").exists() else f'#include "{args.extend}.h"'
        print(f"Класс '{args.class_name}', будет унаследован от класса {args.extend}")

        with open(f"src/{args.class_name}.h", 'w') as file:
            file.write(f"""
#pragma once
{include_path}

namespace godot {{
    class {args.class_name} : public {args.extend} {{
        GDCLASS({args.class_name}, {args.extend})

    protected:
        static void _bind_methods();

    public:
        {args.class_name}();
        ~{args.class_name}();

        void _ready() override;
        void _process(double delta) override;
    }};
}}
            """)

        with open(f"src/{args.class_name}.cpp", 'w') as file:
            file.write(f"""
#include "{args.class_name}.h"
#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/variant/utility_functions.hpp>

namespace godot {'{'}

    void {args.class_name}::_bind_methods() {{
        // Здесь регистрируются методы, свойства и сигналы
    }}

    {args.class_name}::{args.class_name}() {{
        UtilityFunctions::print("GDExtension created via automation, yopta! :3");
    }}

    {args.class_name}::~{args.class_name}() {{
    }}

    void {args.class_name}::_ready() {{
    }}

    void {args.class_name}::_process(double delta) {{
    }}

{'}'}
            """)
        add_include_to_main(args.class_name)
        register_class_in_main(args.class_name, args.extend, args.tool)
    
        if Path("gdscript").exists():
            with open(f"gdscript/{to_snake_case(args.class_name)}.gd", 'w') as file:
                file.write(f"""
extends {args.class_name}

func _ready() -> void:
    pass

func _process(delta: float) -> void:
    pass     
            """)


    elif args.command == "init":
        print("Создаём новый проект!")
        
        try:
            subprocess.run("git clone https://github.com/godotengine/godot-cpp", check=True, shell=True)
        except(KeyboardInterrupt):
            print("Отменил клонирование? Ладненько :)")
            return
        except(subprocess.CalledProcessError):
            print("У тебя нет git?.. Установи его пожалуйста и попробуй снова! :3")
            print("Если git у тебя есть, проверь интернет или наличие godot-cpp в папке твоего проекта.")
            print("Ты можешь продолжить создание проекта, если у тебя уже склонирован godot-cpp, не волнуйся! :3")
            user_answer = input("Продолжить генерацию проекта? (y/n): ")
            if (user_answer.lower() != 'y'): 
                print("Хорошо, пока не будем генерировать проект! :)")
                sys.exit(1)
        
        Path("src").mkdir(exist_ok=True)
        if args.gdscript_friendly:
            Path("gdscript").mkdir(exist_ok=True)

        with open("CMakeLists.txt", 'w') as file:
            file.write(f"""
cmake_minimum_required(VERSION 3.16)
project({args.project_name})
set(GODOTCPP_API_VERSION {args.godot_version})

set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
set(GODOTCPP_USE_HOT_RELOAD ON)

# Подключаем godot-cpp
add_subdirectory(godot-cpp)

# Твои исходники :3
file(GLOB SOURCES "src/*.cpp")
add_library({args.project_name} SHARED ${{SOURCES}})

# Линкуем с godot-cpp
target_link_libraries({args.project_name} PUBLIC godot-cpp)

# Включаем C++17
target_compile_features({args.project_name} PUBLIC cxx_std_17)

# Если не хочешь вручную прописывать инклюды классов godot-cpp и можешь пожертвовать скоростью сборки - оставляй ^_^
file(GLOB GODOTCPP_CLASSES "build/godot-cpp/gen/include/godot_cpp/classes/*")
target_precompile_headers({args.project_name} PRIVATE ${{GODOTCPP_CLASSES}})
            """)

        with open("./src/main.cpp", 'w') as file:
            file.write("""
#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/variant/utility_functions.hpp>
#include <godot_cpp/godot.hpp>
using namespace godot;
    
extern "C" {
GDExtensionBool GDE_EXPORT main_init(
    GDExtensionInterfaceGetProcAddress p_get_proc_address,
    GDExtensionClassLibraryPtr p_library,
    GDExtensionInitialization *r_initialization
) {
    GDExtensionBinding::InitObject init_obj(p_get_proc_address, p_library, r_initialization);
    
    init_obj.register_initializer([](ModuleInitializationLevel p_level) {
        if (p_level == MODULE_INITIALIZATION_LEVEL_SCENE) { // РЕГИСТРИРОВАТЬ КЛАССЫ ЗДЕСЬ:

        }
    });
        
        init_obj.register_terminator([](ModuleInitializationLevel p_level) {
        if (p_level != MODULE_INITIALIZATION_LEVEL_SCENE) return;
    });
        init_obj.set_minimum_library_initialization_level(MODULE_INITIALIZATION_LEVEL_SCENE);
        return init_obj.init();
    }
    
}
            """)

        with open(f"{args.project_name}.gdextension", 'w') as file:
            file.write(f"""
[configuration]
entry_symbol = "main_init"
compatibility_minimum = "{args.godot_version}"
reloadable = true
minimum_initialization_level = "SCENE"

[libraries]
linux.debug.x86_64 = "build/lib{args.project_name}.so"
linux.release.x86_64 = "build_release/lib{args.project_name}.so"
windows.debug.x86_64 = "build/{args.project_name}.dll"
windows.release.x86_64 = "build_release/{args.project_name}.dll"
macos.debug = "build/lib{args.project_name}.dylib"
macos.release = "build_release/lib{args.project_name}.dylib"
            """)
        
        Path("build").mkdir(exist_ok=True)
        Path("build_release").mkdir(exist_ok=True);
        build_and_check_errors()


    elif args.command == "build":
        print("Пересобираю проект, пожалуйста, подожди немного! :3")
        build_and_check_errors(args.release)

    elif args.command == "doctor":
        doctor_check("git")
        doctor_check("cmake")
        doctor_check("godot")

def to_snake_case(name: str) -> str:
    s1 = re.sub(r'(.)([A-Z][a-z]+)', r'\1_\2', name)
    s2 = re.sub(r'([a-z])([A-Z])', r'\1_\2', s1)
    return s2.lower()

def register_class_in_main(class_name: str, extend_class_name: str, tool: bool):
    marker = "if (p_level == MODULE_INITIALIZATION_LEVEL_SCENE) {"
    lines = Path('src/main.cpp').read_text().splitlines()
    
    if not (Path("build/godot-cpp/gen/include/godot_cpp/classes") / f"{to_snake_case(extend_class_name)}.hpp").exists():
        marker = f"_class<{extend_class_name}>"
    
    for i, line in enumerate(lines):
        if marker in line:
            if tool: lines.insert(i + 1, f"\t\t\tClassDB::register_class<{class_name}>();")
            else: lines.insert(i + 1, f"\t\t\tClassDB::register_runtime_class<{class_name}>();")
            break
    else:
        print(f"Дружище... Где '{marker}'?.. :/")
        return
    
    Path('src/main.cpp').write_text("\n".join(lines) + "\n")

def add_include_to_main(class_name: str):
    content = Path("src/main.cpp").read_text()
    include_line = f'#include "{class_name}.h"\n'
    if include_line in content:
        return
    
    Path("src/main.cpp").write_text(include_line + content)

def build_and_check_errors(release: bool = False):
    try:
        if not release:
            subprocess.run("cmake -S . -B ./build -DCMAKE_BUILD_TYPE=Debug -DGODOTCPP_TARGET=template_debug", check=True, shell=True)
            subprocess.run("cmake --build ./build", check=True, shell=True)
        else:
            subprocess.run("cmake -S . -B ./build_release -DCMAKE_BUILD_TYPE=Release -DGODOTCPP_TARGET=template_release", check=True, shell=True)
            subprocess.run("cmake --build build_release", check=True, shell=True)
    except KeyboardInterrupt:
        print("Ты прервал сборку сам... Ну ладненько. До встречи! ^_^")
    except(subprocess.CalledProcessError):
        print("Дружище! Процесс сборки прерван! :(")
        print("Либо у тебя нет cmake (проверь через godot-cpp-cli doctor), либо ошибка в твоём коде C++, либо на этапе сборки чё-то не так пошло.")
        print("Прочитай лог пожалуйста, чтобы понять, что не так :3")

def doctor_check(name: str):
    try:
        subprocess.run([f"{name}", "--version"], check=True, capture_output=True)
        print(f'{name} установлен! ^_^')
    except(FileNotFoundError):
        if name == "godot":
            print("godot у тебя не установлен. Ищу godot-mono...")
            doctor_check("godot-mono")
        elif name == "godot-mono": 
            print("Ни godot, ни godot-mono у тебя не установены! Установи движок! :(")
        else:
            print(f"{name} не установлен! :(")
            
    

if __name__ == "__main__":
    main()