package infinitedomain.darknet.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import infinitedomain.darknet.DarknetGuard;
import infinitedomain.darknet.entity.DatavoreDragon;
import net.minecraft.client.model.EntityModel;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.LivingEntity;

/** Universal post-skin Darknet circuitry and shimmer for living entities. */
public final class DarknetEntityOverlayLayer<T extends LivingEntity, M extends EntityModel<T>> extends RenderLayer<T, M> {
    public static final ResourceLocation CIRCUITRY = ResourceLocation.fromNamespaceAndPath("infinite_domain", "textures/entity/darknet_overlay_static.png");
    public static final ResourceLocation SHIMMER = ResourceLocation.fromNamespaceAndPath("infinite_domain", "textures/entity/darknet_overlay_shimmer.png");
    private static final ResourceLocation DATAVORE_CIRCUITRY = ResourceLocation.fromNamespaceAndPath(
        "infinite_domain", "textures/entity/datavore_circuitry.png"
    );

    public DarknetEntityOverlayLayer(RenderLayerParent<T, M> parent) {
        super(parent);
    }

    @Override
    public void render(PoseStack poses, MultiBufferSource buffers, int packedLight, T entity,
                       float limbSwing, float limbSwingAmount, float partialTicks,
                       float ageInTicks, float netHeadYaw, float headPitch) {
        if (entity.isInvisible() || !DarknetGuard.isDarknet(entity.level())) return;

        ResourceLocation circuitry = entity instanceof DatavoreDragon ? DATAVORE_CIRCUITRY : CIRCUITRY;
        renderOverlay(poses, buffers, 0x00F000F0, circuitry);
        renderOverlay(poses, buffers, 0x00F000F0, SHIMMER);
    }

    private void renderOverlay(PoseStack poses, MultiBufferSource buffers, int packedLight, ResourceLocation texture) {
        VertexConsumer vertices = buffers.getBuffer(RenderType.entityTranslucentEmissive(texture));
        getParentModel().renderToBuffer(poses, vertices, packedLight, OverlayTexture.NO_OVERLAY);
    }
}
