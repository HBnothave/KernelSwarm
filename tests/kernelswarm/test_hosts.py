"""Host allowlist for browser-origin writes.

Loopback stays the default so an accidentally exposed instance cannot be
driven from the network; public deployments opt in explicitly.
"""

from kernelswarm.server import allowed_hosts, host_allowed


def test_loopback_allowed_by_default(monkeypatch):
    monkeypatch.delenv("KERNELSWARM_ALLOWED_HOSTS", raising=False)
    assert host_allowed("127.0.0.1:8765")
    assert host_allowed("localhost:8765")
    assert allowed_hosts() == {"localhost", "127.0.0.1"}


def test_public_host_rejected_without_opt_in(monkeypatch):
    monkeypatch.delenv("KERNELSWARM_ALLOWED_HOSTS", raising=False)
    assert not host_allowed("demo.example.com")
    assert not host_allowed("203.0.113.10:80")


def test_extra_hosts_come_from_env(monkeypatch):
    monkeypatch.setenv("KERNELSWARM_ALLOWED_HOSTS", " demo.example.com , 203.0.113.10 ")
    assert host_allowed("demo.example.com")
    assert host_allowed("demo.example.com:80")
    assert host_allowed("203.0.113.10")
    assert host_allowed("203.0.113.10:80")
    # Loopback must keep working once a public host is added.
    assert host_allowed("127.0.0.1:8765")


def test_unlisted_host_still_rejected(monkeypatch):
    monkeypatch.setenv("KERNELSWARM_ALLOWED_HOSTS", "demo.example.com")
    assert not host_allowed("evil.example.com")
    assert not host_allowed("")


def test_empty_env_entries_are_ignored(monkeypatch):
    monkeypatch.setenv("KERNELSWARM_ALLOWED_HOSTS", ", ,")
    assert allowed_hosts() == {"localhost", "127.0.0.1"}
