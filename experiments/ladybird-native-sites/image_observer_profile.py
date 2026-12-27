"""Keep CSS image observer dispatch safe when callbacks rebuild observers."""


def adapt_image_observer_dispatch(source: str) -> str:
    """Snapshot raw client sets and skip clients removed by earlier callbacks.

    Updating an image can invalidate layout styles, which destroys image
    observers and unregisters them from ImageStyleValue::m_clients. Iterating
    that HashTable directly can then call through a freed observer pointer.
    """
    update_loop = """                for (auto* client : self.m_clients)
                    client->image_style_value_did_update(self);"""
    update_snapshot = """                auto clients_to_update = self.m_clients;
                for (auto* client : clients_to_update) {
                    if (self.m_clients.contains(client))
                        client->image_style_value_did_update(self);
                }"""
    animation_loop = """                    for (auto* client : self.m_clients) {
                        if (auto document = client->document()) {"""
    animation_snapshot = """                    auto clients_to_animate = self.m_clients;
                    for (auto* client : clients_to_animate) {
                        if (!self.m_clients.contains(client))
                            continue;
                        if (auto document = client->document()) {"""
    assert source.count(update_loop) == 1, "upstream image observer update loop changed"
    assert source.count(animation_loop) == 1, "upstream image observer animation loop changed"
    return source.replace(update_loop, update_snapshot, 1).replace(animation_loop, animation_snapshot, 1)
