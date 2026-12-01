package infinitedomain.bootcompat;

import dev.ryanhcode.shipregistry.network.ClientboundShipRegistryScreenPayload;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;

final class ShipManagerCompat {
    private ShipManagerCompat() {}

    static void registerReply(RegisterPayloadHandlersEvent event) {
        // Ship Manager 1.1 declares its clientbound reply only on the physical client.
        // The dedicated server also needs its codec for negotiation and encoding.
        event.registrar("1").playToClient(
            ClientboundShipRegistryScreenPayload.TYPE,
            ClientboundShipRegistryScreenPayload.STREAM_CODEC,
            (payload, context) -> {}
        );
    }
}
