#include "vksample/App.hpp"
#include "vksample/RuntimeConfig.hpp"

#include <exception>
#include <iostream>

int main(int argc, char** argv) {
    try {
        return vksample::run(vksample::parseArgs(argc, argv));
    } catch (const std::exception& ex) {
        std::cerr << vksample::runtime_config::kDiagnosticAppFatalPrefix << ex.what() << '\n';
        return 2;
    }
}
