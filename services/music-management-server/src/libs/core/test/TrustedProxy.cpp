/*
 * Copyright (C) 2026 Teun Schriks
 *
 * This file is part of LMS.
 */

#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>

#include <unistd.h>

#include <gtest/gtest.h>

#include "core/IConfig.hpp"
#include "core/TrustedProxy.hpp"

namespace lms::core::trustedProxy::tests
{
    TEST(TrustedProxy, splitEntries_commasAndSpaces)
    {
        EXPECT_EQ(splitEntries("192.0.2.30"), (std::vector<std::string>{ "192.0.2.30" }));
        EXPECT_EQ(splitEntries(" 127.0.0.1, ::1 ,172.16.0.0/12,"), (std::vector<std::string>{ "127.0.0.1", "::1", "172.16.0.0/12" }));
        EXPECT_EQ(splitEntries("192.0.2.30 198.51.100.0/24"), (std::vector<std::string>{ "192.0.2.30", "198.51.100.0/24" }));
        EXPECT_TRUE(splitEntries("").empty());
        EXPECT_TRUE(splitEntries(" , ").empty());
    }

    TEST(TrustedProxy, isValidEntry_addressesAndRanges)
    {
        EXPECT_TRUE(isValidEntry("127.0.0.1"));
        EXPECT_TRUE(isValidEntry("::1"));
        EXPECT_TRUE(isValidEntry("192.0.2.30"));
        EXPECT_TRUE(isValidEntry("172.16.0.0/12"));
        EXPECT_TRUE(isValidEntry("192.0.2.30/32"));
        EXPECT_TRUE(isValidEntry("fd00::/8"));
    }

    TEST(TrustedProxy, isValidEntry_refusesEveryPeerAndGarbage)
    {
        // A prefix of 0 trusts the whole internet: any client could name its own address.
        EXPECT_FALSE(isValidEntry("0.0.0.0/0"));
        EXPECT_FALSE(isValidEntry("::/0"));
        EXPECT_FALSE(isValidEntry(""));
        EXPECT_FALSE(isValidEntry("npm.lan"));
        EXPECT_FALSE(isValidEntry("192.0.2.300"));
        EXPECT_FALSE(isValidEntry("192.0.2.0/33"));
        EXPECT_FALSE(isValidEntry("192.0.2.0/"));
        EXPECT_FALSE(isValidEntry("/24"));
    }

    namespace
    {
        // A config file with trusted-proxies set to loopback only, deleted on destruction.
        class ConfigFile
        {
        public:
            ConfigFile()
                : _path{ std::filesystem::temp_directory_path() / ("lms-trusted-proxy-test-" + std::to_string(::getpid()) + ".conf") }
            {
                std::ofstream out{ _path };
                out << "trusted-proxies = ( \"127.0.0.1\", \"::1\" );\n";
            }
            ~ConfigFile()
            {
                std::error_code ec;
                std::filesystem::remove(_path, ec);
            }
            ConfigFile(const ConfigFile&) = delete;
            ConfigFile& operator=(const ConfigFile&) = delete;

            const std::filesystem::path& path() const { return _path; }

        private:
            std::filesystem::path _path;
        };

        std::vector<std::string> visitTrustedProxies(IConfig& config)
        {
            std::vector<std::string> res;
            config.visitStrings("trusted-proxies", [&](std::string_view value) { res.emplace_back(value); }, { "default" });
            return res;
        }
    } // namespace

    TEST(TrustedProxy, config_fileWhenNoEnvironment)
    {
        ::unsetenv("LMS_TRUSTED_PROXIES");
        ConfigFile file;
        const auto config{ createConfig(file.path()) };
        EXPECT_EQ(visitTrustedProxies(*config), (std::vector<std::string>{ "127.0.0.1", "::1" }));
    }

    TEST(TrustedProxy, config_environmentReplacesTheList)
    {
        ::setenv("LMS_TRUSTED_PROXIES", " 127.0.0.1, 172.16.0.0/12 ,,192.0.2.30", 1);
        ConfigFile file;
        const auto config{ createConfig(file.path()) };
        EXPECT_EQ(visitTrustedProxies(*config), (std::vector<std::string>{ "127.0.0.1", "172.16.0.0/12", "192.0.2.30" }));
        ::unsetenv("LMS_TRUSTED_PROXIES");
    }

    TEST(TrustedProxy, config_emptyEnvironmentCountsAsUnset)
    {
        ::setenv("LMS_TRUSTED_PROXIES", "", 1);
        ConfigFile file;
        const auto config{ createConfig(file.path()) };
        EXPECT_EQ(visitTrustedProxies(*config), (std::vector<std::string>{ "127.0.0.1", "::1" }));
        ::unsetenv("LMS_TRUSTED_PROXIES");
    }

    TEST(TrustedProxy, config_behindReverseProxyFromEnvironment)
    {
        ConfigFile file;
        const auto config{ createConfig(file.path()) };
        ::unsetenv("LMS_BEHIND_REVERSE_PROXY");
        EXPECT_FALSE(config->getBool("behind-reverse-proxy", false));
        ::setenv("LMS_BEHIND_REVERSE_PROXY", "true", 1);
        EXPECT_TRUE(config->getBool("behind-reverse-proxy", false));
        ::setenv("LMS_BEHIND_REVERSE_PROXY", "false", 1);
        EXPECT_FALSE(config->getBool("behind-reverse-proxy", true));
        ::unsetenv("LMS_BEHIND_REVERSE_PROXY");
    }
} // namespace lms::core::trustedProxy::tests
