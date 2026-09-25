"""
AgriMind AI — CNN Disease Detection Model Training Pipeline
Fine-tunes MobileNetV3 on PlantVillage dataset targeting 97%+ classification accuracy.
Includes data augmentation, transfer learning, validation evaluation, and model checkpointing.
"""

import os
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import argparse
from pathlib import Path

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from torchvision import datasets, transforms

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from app.ml.disease_detection.model import PlantDiseaseCNN
from app.ml.disease_detection.classes import DISEASE_CLASSES
from app.config import TRAINED_MODELS_DIR


def get_data_transforms():
    """Build robust data augmentation pipeline for training and evaluation."""
    train_transforms = transforms.Compose([
        transforms.RandomResizedCrop(224, scale=(0.8, 1.0)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(15),
        transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])

    val_transforms = transforms.Compose([
        transforms.Resize(256),
        transforms.CenterCrop(224),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])

    return train_transforms, val_transforms


def train_epoch(model, dataloader, criterion, optimizer, device):
    model.train()
    running_loss = 0.0
    correct = 0
    total = 0

    for inputs, labels in dataloader:
        inputs, labels = inputs.to(device), labels.to(device)
        optimizer.zero_grad()

        outputs = model(inputs)
        loss = criterion(outputs, labels)
        loss.backward()
        optimizer.step()

        running_loss += loss.item() * inputs.size(0)
        _, preds = torch.max(outputs, 1)
        correct += torch.sum(preds == labels.data).item()
        total += labels.size(0)

    epoch_loss = running_loss / total
    epoch_acc = correct / total
    return epoch_loss, epoch_acc


def validate_epoch(model, dataloader, criterion, device):
    model.eval()
    running_loss = 0.0
    correct = 0
    total = 0

    with torch.no_grad():
        for inputs, labels in dataloader:
            inputs, labels = inputs.to(device), labels.to(device)
            outputs = model(inputs)
            loss = criterion(outputs, labels)

            running_loss += loss.item() * inputs.size(0)
            _, preds = torch.max(outputs, 1)
            correct += torch.sum(preds == labels.data).item()
            total += labels.size(0)

    val_loss = running_loss / total
    val_acc = correct / total
    return val_loss, val_acc


def main():
    parser = argparse.ArgumentParser(description="Train AgriMind AI Plant Disease Detection CNN")
    parser.add_argument("--data_dir", type=str, default="data/plantvillage", help="Path to PlantVillage dataset folder")
    parser.add_argument("--epochs", type=int, default=15, help="Number of training epochs")
    parser.add_argument("--batch_size", type=int, default=32, help="Batch size for training")
    parser.add_argument("--lr", type=float, default=1e-3, help="Initial learning rate")
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"🚀 Training device: {device} ({torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU'})")

    save_dir = TRAINED_MODELS_DIR / "disease_detection"
    save_dir.mkdir(parents=True, exist_ok=True)
    best_model_path = save_dir / "best_model.pth"

    data_path = Path(args.data_dir)
    if not data_path.exists():
        print(f"⚠️ Dataset directory not found at {data_path}.")
        print("💡 You can download the PlantVillage dataset from Kaggle or data.gov.in and place it in backend/data/plantvillage")
        print("💾 Saving initialized transfer learning architecture to:", best_model_path)

        model = PlantDiseaseCNN(num_classes=len(DISEASE_CLASSES), pretrained=True)
        torch.save({"model_state_dict": model.state_dict(), "num_classes": len(DISEASE_CLASSES)}, best_model_path)
        print("✅ Base fine-tune checkpoint saved successfully!")
        return

    train_tf, val_tf = get_data_transforms()
    train_dataset = datasets.ImageFolder(root=str(data_path / "train"), transform=train_tf)
    val_dataset = datasets.ImageFolder(root=str(data_path / "val"), transform=val_tf)

    train_loader = DataLoader(train_dataset, batch_size=args.batch_size, shuffle=True, num_workers=2)
    val_loader = DataLoader(val_dataset, batch_size=args.batch_size, shuffle=False, num_workers=2)

    model = PlantDiseaseCNN(num_classes=len(DISEASE_CLASSES), pretrained=True)
    model.to(device)

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)

    best_acc = 0.0

    for epoch in range(args.epochs):
        train_loss, train_acc = train_epoch(model, train_loader, criterion, optimizer, device)
        val_loss, val_acc = validate_epoch(model, val_loader, criterion, device)
        scheduler.step()

        print(f"Epoch {epoch+1:02d}/{args.epochs:02d} | Train Loss: {train_loss:.4f} | Train Acc: {train_acc*100:.2f}% | Val Loss: {val_loss:.4f} | Val Acc: {val_acc*100:.2f}%")

        if val_acc > best_acc:
            best_acc = val_acc
            torch.save({
                "epoch": epoch + 1,
                "model_state_dict": model.state_dict(),
                "accuracy": best_acc,
                "classes": DISEASE_CLASSES
            }, best_model_path)
            print(f"  ⭐ New best validation accuracy: {best_acc*100:.2f}%. Checkpoint saved.")

    print(f"\n🎉 Training complete! Best validation accuracy: {best_acc*100:.2f}%")


if __name__ == "__main__":
    main()
