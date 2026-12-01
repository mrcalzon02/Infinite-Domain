package infinitedomain.darknet.client;

import infinitedomain.darknet.entity.DarknetEntities;
import net.minecraft.client.renderer.entity.CowRenderer;
import net.minecraft.client.renderer.entity.FoxRenderer;
import net.minecraft.client.renderer.entity.RabbitRenderer;
import net.minecraft.client.renderer.entity.SlimeRenderer;
import net.minecraft.client.renderer.entity.WanderingTraderRenderer;
import net.minecraft.client.renderer.entity.WolfRenderer;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;

public final class DarknetClient {
    private DarknetClient() {}

    public static void register(IEventBus bus) {
        bus.addListener(DarknetClient::registerRenderers);
    }

    private static void registerRenderers(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(DarknetEntities.DARKNET_TRADER.get(), WanderingTraderRenderer::new);
        event.registerEntityRenderer(DarknetEntities.DARKNET_RABBIT.get(), RabbitRenderer::new);
        event.registerEntityRenderer(DarknetEntities.DARKNET_COW.get(), CowRenderer::new);
        event.registerEntityRenderer(DarknetEntities.DARKNET_HOUND.get(), WolfRenderer::new);
        event.registerEntityRenderer(DarknetEntities.DARKNET_FOX.get(), FoxRenderer::new);
        event.registerEntityRenderer(DarknetEntities.DARKNET_SLIME.get(), SlimeRenderer::new);
    }
}
